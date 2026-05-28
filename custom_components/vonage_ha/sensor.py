"""Sensor platform for Vonage HA voice alerts."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from homeassistant.components.sensor import SensorEntity, SensorEntityDescription
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from . import VonageAIData
from .const import DOMAIN


@dataclass(frozen=True, kw_only=True)
class VonageAISensorDescription(SensorEntityDescription):
    """Sensor description."""

    value_fn: Callable[[VonageAIData], Any]


SENSORS: tuple[VonageAISensorDescription, ...] = (
    VonageAISensorDescription(
        key="last_status",
        translation_key="last_status",
        icon="mdi:phone-log",
        value_fn=lambda data: data.last_status,
    ),
    VonageAISensorDescription(
        key="last_call_uuid",
        translation_key="last_call_uuid",
        icon="mdi:identifier",
        value_fn=lambda data: data.last_call_uuid,
    ),
    VonageAISensorDescription(
        key="last_error",
        translation_key="last_error",
        icon="mdi:alert-circle-outline",
        value_fn=lambda data: data.last_error,
    ),
    VonageAISensorDescription(
        key="last_recipient",
        translation_key="last_recipient",
        icon="mdi:account-voice",
        value_fn=lambda data: data.last_recipient,
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up sensors."""
    data: VonageAIData = hass.data[DOMAIN][entry.entry_id]
    async_add_entities(VonageAISensor(entry, data, description) for description in SENSORS)


class VonageAISensor(SensorEntity):
    """Vonage HA sensor."""

    entity_description: VonageAISensorDescription
    _attr_has_entity_name = True

    def __init__(
        self,
        entry: ConfigEntry,
        data: VonageAIData,
        description: VonageAISensorDescription,
    ) -> None:
        self._data = data
        self.entity_description = description
        self._attr_unique_id = f"{entry.entry_id}_{description.key}"
        self._attr_device_info = {
            "identifiers": {(DOMAIN, entry.entry_id)},
            "name": entry.title,
            "manufacturer": "Vonage",
            "model": "Voice API",
        }

    @property
    def native_value(self) -> Any:
        """Return state."""
        return self.entity_description.value_fn(self._data)

