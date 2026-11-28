"""Vonage HA voice alerts integration."""

from __future__ import annotations

import asyncio
import logging
from dataclasses import dataclass
from datetime import datetime, timezone

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, ServiceCall, SupportsResponse
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.dispatcher import async_dispatcher_send
from homeassistant.helpers.storage import Store

from .client import FINAL_STATUSES, VonageCallResult, VonageError, VonageVoiceClient
from .const import (
    ATTR_LANGUAGE,
    ATTR_MESSAGE,
    ATTR_PREMIUM,
    ATTR_RECIPIENT_NAME,
    ATTR_STYLE,
    ATTR_TO_NUMBER,
    ATTR_VOICE,
    CONF_APPLICATION_ID,
    CONF_DEFAULT_LANGUAGE,
    CONF_DEFAULT_PREMIUM,
    CONF_DEFAULT_RECIPIENT,
    CONF_DEFAULT_STYLE,
    CONF_DEFAULT_VOICE,
    CONF_FROM_NUMBER,
    CONF_PRIVATE_KEY,
    DEFAULT_PREMIUM,
    DEFAULT_STYLE,
    DOMAIN,
    PLATFORMS,
    SERVICE_CALL,
    SERVICE_TEST_CALL,
)

_LOGGER = logging.getLogger(__name__)


@dataclass
class VonageAIData:
    """Runtime data for one config entry."""

    client: VonageVoiceClient
    last_status: str = "idle"
    last_call_uuid: str | None = None
    last_error: str | None = None
    last_recipient: str | None = None
    last_attempt: str | None = None
    last_observed: str | None = None
    http_status: int | None = None
    outcome_verified: bool = False
    monitor: asyncio.Task | None = None
    busy: bool = False
    store: Store | None = None


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Set up a config entry."""
    hass.data.setdefault(DOMAIN, {})
    session = async_get_clientsession(hass)
    client = VonageVoiceClient(
        session=session,
        application_id=entry.data[CONF_APPLICATION_ID],
        private_key=entry.data[CONF_PRIVATE_KEY],
        from_number=entry.data[CONF_FROM_NUMBER],
    )
    data = VonageAIData(client=client, store=Store(hass, 1, f"{DOMAIN}_{entry.entry_id}"))
    saved = await data.store.async_load()
    if saved:
        for key in STATE_FIELDS:
            if key in saved:
                setattr(data, key, saved[key])
        if data.last_status in {"submitting", "started", "ringing", "answered", "machine"}:
            data.last_status = "unknown"
            data.last_error = "monitor_interrupted_by_restart"
            data.outcome_verified = False
    hass.data[DOMAIN][entry.entry_id] = data

    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)

    if not hass.services.has_service(DOMAIN, SERVICE_CALL):
        _register_services(hass)

    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Unload a config entry."""
    data = hass.data[DOMAIN][entry.entry_id]
    if data.monitor:
        data.monitor.cancel()
    unload_ok = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if unload_ok:
        hass.data[DOMAIN].pop(entry.entry_id, None)
        if not hass.data[DOMAIN]:
            for service in (SERVICE_CALL, SERVICE_TEST_CALL, "check_connection", "refresh_status"):
                hass.services.async_remove(DOMAIN, service)
    return unload_ok


def _register_services(hass: HomeAssistant) -> None:
    async def handle_call(call: ServiceCall) -> dict:
        entry = _entry_from_call(hass, call)
        result = await _send_call(
            hass,
            entry,
            to_number=call.data[ATTR_TO_NUMBER],
            message=call.data[ATTR_MESSAGE],
            language=call.data.get(ATTR_LANGUAGE),
            voice=call.data.get(ATTR_VOICE),
            style=call.data.get(ATTR_STYLE),
            premium=call.data.get(ATTR_PREMIUM),
            recipient_name=call.data.get(ATTR_RECIPIENT_NAME),
        )
        return {"uuid": result.uuid, "status": result.status, "outcome_verified": False}

    async def handle_test_call(call: ServiceCall) -> dict:
        entry = _entry_from_call(hass, call)
        result = await _send_call(
            hass,
            entry,
            to_number=entry.data[CONF_DEFAULT_RECIPIENT],
            message=call.data.get(
                ATTR_MESSAGE,
                "Esta es una llamada de prueba del sistema Home Assistant. La integración con Vonage funciona correctamente.",
            ),
            language=call.data.get(ATTR_LANGUAGE),
            voice=call.data.get(ATTR_VOICE),
            style=call.data.get(ATTR_STYLE),
            premium=call.data.get(ATTR_PREMIUM),
            recipient_name="Default recipient",
        )
        return {"uuid": result.uuid, "status": result.status, "outcome_verified": False}

    async def check_connection(call: ServiceCall) -> dict:
        entry = _entry_from_call(hass, call)
        try:
            return await hass.data[DOMAIN][entry.entry_id].client.check_connection()
        except VonageError as err:
            raise HomeAssistantError(str(err)) from None

    async def refresh_status(call: ServiceCall) -> dict:
        entry = _entry_from_call(hass, call)
        data = hass.data[DOMAIN][entry.entry_id]
        if data.busy or not data.last_call_uuid:
            raise HomeAssistantError("No call available for status query")
        await _observe(hass, entry, data)
        return {"status": data.last_status, "outcome_verified": data.outcome_verified}

    hass.services.async_register(
        DOMAIN, SERVICE_CALL, handle_call, supports_response=SupportsResponse.OPTIONAL
    )
    hass.services.async_register(
        DOMAIN, SERVICE_TEST_CALL, handle_test_call, supports_response=SupportsResponse.OPTIONAL
    )
    hass.services.async_register(
        DOMAIN, "check_connection", check_connection, supports_response=SupportsResponse.ONLY
    )
    hass.services.async_register(
        DOMAIN, "refresh_status", refresh_status, supports_response=SupportsResponse.OPTIONAL
    )


def _entry_from_call(hass: HomeAssistant, call: ServiceCall) -> ConfigEntry:
    entries = hass.config_entries.async_entries(DOMAIN)
    entry_id = call.data.get("config_entry_id")
    if entry_id:
        for entry in entries:
            if entry.entry_id == entry_id:
                return entry
        raise HomeAssistantError(f"No Vonage HA config entry found for {entry_id}")

    if len(entries) == 1 and entries[0].entry_id in hass.data.get(DOMAIN, {}):
        return entries[0]

    raise HomeAssistantError("config_entry_id is required when multiple Vonage HA entries exist")


async def _send_call(
    hass: HomeAssistant,
    entry: ConfigEntry,
    to_number: str,
    message: str,
    language: str | None,
    voice: str | None,
    style: int | None,
    premium: bool | None,
    recipient_name: str | None,
) -> VonageCallResult:
    data: VonageAIData = hass.data[DOMAIN][entry.entry_id]
    if data.busy or (data.monitor and not data.monitor.done()):
        raise HomeAssistantError("A Vonage call is already pending; no additional call was sent")
    data.busy = True
    data.last_attempt = _now()
    data.last_status = "submitting"
    data.last_call_uuid = None
    data.last_error = None
    data.http_status = None
    data.last_observed = None
    data.outcome_verified = False
    data.last_recipient = "***" + str(to_number)[-2:]
    await _publish(hass, entry, data)
    try:
        options = entry.options
        configured_voice = options.get(CONF_DEFAULT_VOICE, entry.data.get(CONF_DEFAULT_VOICE))
        resolved_voice = voice if voice is not None else configured_voice
        if style is not None:
            if isinstance(style, bool) or float(style) != int(style):
                raise VonageError("invalid_voice_style")
            resolved_style = int(style)
        elif resolved_voice and str(resolved_voice).isdigit():
            resolved_style, resolved_voice = int(resolved_voice), None
        elif not resolved_voice:
            resolved_style = int(
                options.get(CONF_DEFAULT_STYLE, entry.data.get(CONF_DEFAULT_STYLE, DEFAULT_STYLE))
            )
        else:
            resolved_style = None
        result = await data.client.call(
            to_number=to_number,
            message=message,
            language=language
            or options.get(CONF_DEFAULT_LANGUAGE, entry.data[CONF_DEFAULT_LANGUAGE]),
            voice=resolved_voice,
            style=resolved_style,
            premium=bool(
                premium
                if premium is not None
                else options.get(
                    CONF_DEFAULT_PREMIUM, entry.data.get(CONF_DEFAULT_PREMIUM, DEFAULT_PREMIUM)
                )
            ),
        )
    except Exception as err:
        safe = err if isinstance(err, VonageError) else VonageError("local_call_error")
        data.last_status = "unknown" if safe.uncertain else "error"
        data.last_error = safe.code
        data.http_status = safe.http_status
        await _publish(hass, entry, data)
        _LOGGER.warning("Vonage request failed: %s", safe)
        raise HomeAssistantError(str(safe)) from None
    finally:
        data.busy = False

    data.last_status = result.status
    data.last_call_uuid = result.uuid
    data.http_status = result.response["http_status"]
    data.monitor = entry.async_create_background_task(
        hass, _monitor(hass, entry, data), "vonage_call_status"
    )
    await _publish(hass, entry, data)
    _LOGGER.info("Vonage request accepted; final call outcome not yet verified")
    return result


STATE_FIELDS = (
    "last_status",
    "last_call_uuid",
    "last_error",
    "last_recipient",
    "last_attempt",
    "last_observed",
    "http_status",
    "outcome_verified",
)


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


async def _publish(hass, entry, data):
    async_dispatcher_send(hass, f"{DOMAIN}_{entry.entry_id}")
    try:
        await data.store.async_save({key: getattr(data, key) for key in STATE_FIELDS})
    except OSError:
        _LOGGER.error("Vonage result storage failed; do not repeat the call automatically")


async def _observe(hass, entry, data):
    call_id = data.last_call_uuid
    try:
        result = await data.client.get_call(call_id)
    except VonageError as err:
        if call_id != data.last_call_uuid:
            return
        data.last_error = err.code
        data.http_status = err.http_status
        await _publish(hass, entry, data)
        raise HomeAssistantError(str(err)) from None
    if call_id != data.last_call_uuid or data.outcome_verified:
        return
    data.last_status = result.status
    data.last_observed = _now()
    data.outcome_verified = result.status in FINAL_STATUSES
    data.last_error = None
    data.http_status = result.response["http_status"]
    await _publish(hass, entry, data)


async def _monitor(hass, entry, data):
    # GET only. A timeout never retries or hangs up the telephone call.
    try:
        for _ in range(36):
            await asyncio.sleep(5)
            await _observe(hass, entry, data)
            if data.outcome_verified:
                _LOGGER.info("Vonage final status observed: %s", data.last_status)
                return
        data.last_error = "final_status_not_observed"
        await _publish(hass, entry, data)
    except HomeAssistantError:
        _LOGGER.warning("Vonage status query failed; final outcome unverified")
