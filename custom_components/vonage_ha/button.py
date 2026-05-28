"""Button platform for Vonage HA voice alerts."""

from __future__ import annotations

from homeassistant.components.button import ButtonEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from . import _send_call
from .const import (
    CONF_DEFAULT_LANGUAGE,
    CONF_DEFAULT_RECIPIENT,
    CONF_DEFAULT_VOICE,
    DOMAIN,
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up buttons."""
    async_add_entities([VonageAITestCallButton(hass, entry)])


class VonageAITestCallButton(ButtonEntity):
    """Test call button."""

    _attr_has_entity_name = True
    _attr_translation_key = "test_call"
    _attr_icon = "mdi:phone-outgoing"

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        self.hass = hass
        self.entry = entry
        self._attr_unique_id = f"{entry.entry_id}_test_call"
        self._attr_device_info = {
            "identifiers": {(DOMAIN, entry.entry_id)},
            "name": entry.title,
            "manufacturer": "Vonage",
            "model": "Voice API",
        }

    async def async_press(self) -> None:
        """Place a test call."""
        await _send_call(
            self.hass,
            self.entry,
            to_number=self.entry.data[CONF_DEFAULT_RECIPIENT],
            message="Home Assistant Vonage test call.",
            language=self.entry.data[CONF_DEFAULT_LANGUAGE],
            voice=self.entry.data.get(CONF_DEFAULT_VOICE),
            recipient_name="Default recipient",
        )

