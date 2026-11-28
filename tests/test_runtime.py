"""Exercise runtime behavior with minimal HA service/storage doubles, no network."""

import importlib.util
import sys
from pathlib import Path
from types import ModuleType, SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

import pytest


@pytest.fixture
def integration(monkeypatch):
    modules = {
        "homeassistant": {},
        "homeassistant.helpers": {},
        "homeassistant.config_entries": {"ConfigEntry": object},
        "homeassistant.core": {
            "HomeAssistant": object,
            "ServiceCall": object,
            "SupportsResponse": SimpleNamespace(ONLY="only", OPTIONAL="optional"),
        },
        "homeassistant.exceptions": {
            "HomeAssistantError": type("HomeAssistantError", (Exception,), {})
        },
        "homeassistant.const": {"Platform": SimpleNamespace(SENSOR="sensor", BUTTON="button")},
        "homeassistant.helpers.aiohttp_client": {"async_get_clientsession": MagicMock()},
        "homeassistant.helpers.dispatcher": {"async_dispatcher_send": MagicMock()},
        "homeassistant.helpers.storage": {"Store": MagicMock()},
    }
    for name, attrs in modules.items():
        mod = ModuleType(name)
        mod.__dict__.update(attrs)
        monkeypatch.setitem(sys.modules, name, mod)
    root = Path(__file__).parents[1] / "custom_components/vonage_ha"
    spec = importlib.util.spec_from_file_location(
        "vonage_runtime_test", root / "__init__.py", submodule_search_locations=[str(root)]
    )
    mod = importlib.util.module_from_spec(spec)
    monkeypatch.setitem(sys.modules, spec.name, mod)
    spec.loader.exec_module(mod)
    return mod


@pytest.fixture
def runtime(integration):
    client = SimpleNamespace(call=AsyncMock(), get_call=AsyncMock())
    data = integration.VonageAIData(client=client, store=SimpleNamespace(async_save=AsyncMock()))
    tasks = []

    def background(hass, coroutine, name):
        coroutine.close()  # We test the monitor explicitly, never launch detached test tasks.
        task = MagicMock()
        task.done.return_value = False
        tasks.append(task)
        return task

    entry = SimpleNamespace(
        entry_id="entry",
        options={},
        data={"default_language": "es-ES", "default_voice": "1"},
        async_create_background_task=background,
    )
    hass = SimpleNamespace(data={"vonage_ha": {"entry": data}})
    return hass, entry, data


async def send(mod, runtime):
    h, e, d = runtime
    return await mod._send_call(h, e, "447700900002", "test", None, None, None, None, None)


@pytest.mark.asyncio
async def test_http_failure_published_and_propagated(integration, runtime):
    h, e, d = runtime
    d.client.call.side_effect = integration.VonageError("authentication_failed", 401)
    with pytest.raises(integration.HomeAssistantError, match="authentication_failed"):
        await send(integration, runtime)
    assert d.last_status == "error" and d.http_status == 401
    assert d.last_error == "authentication_failed" and d.last_attempt
    assert d.last_recipient == "***02"
    assert "447700900002" not in str(d.store.async_save.call_args)
    assert d.busy is False


@pytest.mark.asyncio
async def test_ambiguous_creation_remains_unknown(integration, runtime):
    h, e, d = runtime
    d.client.call.side_effect = integration.VonageError("network_result_unknown", uncertain=True)
    with pytest.raises(integration.HomeAssistantError, match="network_result_unknown"):
        await send(integration, runtime)
    assert d.last_status == "unknown" and d.outcome_verified is False
    d.client.call.assert_awaited_once()


@pytest.mark.asyncio
async def test_acceptance_and_duplicate_protection(integration, runtime):
    h, e, d = runtime
    d.client.call.return_value = integration.VonageCallResult(
        "call-id", "started", {"http_status": 201}
    )
    await send(integration, runtime)
    assert d.last_status == "started" and d.outcome_verified is False
    assert d.client.call.call_args.kwargs["style"] == 1
    with pytest.raises(integration.HomeAssistantError, match="already pending"):
        await send(integration, runtime)
    d.client.call.assert_awaited_once()


@pytest.mark.asyncio
async def test_monitor_reads_final_result_without_creating(integration, runtime, monkeypatch):
    h, e, d = runtime
    d.last_call_uuid = "call-id"
    d.last_status = "started"
    d.client.get_call.side_effect = [
        integration.VonageCallResult("call-id", "ringing", {"http_status": 200}),
        integration.VonageCallResult("call-id", "completed", {"http_status": 200}),
    ]
    monkeypatch.setattr(integration.asyncio, "sleep", AsyncMock())
    await integration._monitor(h, e, d)
    assert d.last_status == "completed" and d.outcome_verified is True and d.last_observed
    assert d.client.get_call.await_count == 2
    d.client.call.assert_not_called()


@pytest.mark.asyncio
async def test_monitor_query_failure_not_completed(integration, runtime, monkeypatch):
    h, e, d = runtime
    d.last_call_uuid = "call-id"
    d.last_status = "started"
    d.client.get_call.side_effect = integration.VonageError("network_error")
    monkeypatch.setattr(integration.asyncio, "sleep", AsyncMock())
    await integration._monitor(h, e, d)
    assert d.last_status == "started" and d.outcome_verified is False
    assert d.last_error == "network_error"
    d.client.call.assert_not_called()


@pytest.mark.asyncio
async def test_monitor_is_bounded(integration, runtime, monkeypatch):
    h, e, d = runtime
    d.last_call_uuid = "call-id"
    d.client.get_call.return_value = integration.VonageCallResult(
        "call-id", "ringing", {"http_status": 200}
    )
    monkeypatch.setattr(integration.asyncio, "sleep", AsyncMock())
    await integration._monitor(h, e, d)
    assert d.client.get_call.await_count == 36
    assert d.last_error == "final_status_not_observed" and d.outcome_verified is False
    d.client.call.assert_not_called()
