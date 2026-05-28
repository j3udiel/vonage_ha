"""Vonage HA voice alerts integration."""

from __future__ import annotations

from dataclasses import dataclass
import logging
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, ServiceCall
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .client import VonageCallResult, VonageVoiceClient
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
    last_message: str | None = None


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
    hass.data[DOMAIN][entry.entry_id] = VonageAIData(client=client)

    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)

    if not hass.services.has_service(DOMAIN, SERVICE_CALL):
        _register_services(hass)

    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Unload a config entry."""
    unload_ok = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if unload_ok:
        hass.data[DOMAIN].pop(entry.entry_id, None)
    return unload_ok


def _register_services(hass: HomeAssistant) -> None:
    async def handle_call(call: ServiceCall) -> None:
        entry = _entry_from_call(hass, call)
        await _send_call(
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

    async def handle_test_call(call: ServiceCall) -> None:
        entry = _entry_from_call(hass, call)
        await _send_call(
            hass,
            entry,
            to_number=entry.data[CONF_DEFAULT_RECIPIENT],
            message=call.data.get(ATTR_MESSAGE, "Home Assistant Vonage test call."),
            language=call.data.get(ATTR_LANGUAGE),
            voice=call.data.get(ATTR_VOICE),
            style=call.data.get(ATTR_STYLE),
            premium=call.data.get(ATTR_PREMIUM),
            recipient_name="Default recipient",
        )

    hass.services.async_register(DOMAIN, SERVICE_CALL, handle_call)
    hass.services.async_register(DOMAIN, SERVICE_TEST_CALL, handle_test_call)


def _entry_from_call(hass: HomeAssistant, call: ServiceCall) -> ConfigEntry:
    entries = hass.config_entries.async_entries(DOMAIN)
    entry_id = call.data.get("config_entry_id")
    if entry_id:
        for entry in entries:
            if entry.entry_id == entry_id:
                return entry
        raise HomeAssistantError(f"No Vonage HA config entry found for {entry_id}")

    if len(entries) == 1:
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
    options = entry.options
    configured_style = options.get(
        CONF_DEFAULT_STYLE,
        entry.data.get(CONF_DEFAULT_STYLE, DEFAULT_STYLE),
    )
    configured_voice = options.get(CONF_DEFAULT_VOICE, entry.data.get(CONF_DEFAULT_VOICE))
    resolved_voice = voice if voice is not None else configured_voice
    resolved_style = int(style) if style is not None else None
    if resolved_style is None and not resolved_voice:
        resolved_style = int(configured_style)
    try:
        result = await data.client.call(
            to_number=to_number,
            message=message,
            language=language or options.get(CONF_DEFAULT_LANGUAGE, entry.data[CONF_DEFAULT_LANGUAGE]),
            voice=resolved_voice,
            style=resolved_style,
            premium=bool(
                resolved_style is not None
                and (
                    premium
                    if premium is not None
                    else options.get(
                        CONF_DEFAULT_PREMIUM,
                        entry.data.get(CONF_DEFAULT_PREMIUM, DEFAULT_PREMIUM),
                    )
                )
            ),
        )
    except Exception as err:  # noqa: BLE001
        data.last_status = "error"
        data.last_error = str(err)
        raise HomeAssistantError(f"Vonage call failed: {err}") from err

    data.last_status = result.status
    data.last_call_uuid = result.uuid
    data.last_error = None
    data.last_recipient = recipient_name or to_number
    data.last_message = message
    _LOGGER.info("Vonage call created: %s", result.uuid)
    return result
