"""Closed bedroom window."""

from __future__ import annotations

from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .data import texts


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Add the bedroom window."""
    async_add_entities([Window(texts(hass)["bedroom_window"])])


class Window(BinarySensorEntity):
    """Fixed closed window."""

    _attr_device_class = BinarySensorDeviceClass.WINDOW
    _attr_is_on = False
    _attr_unique_id = "bedroom_window"

    def __init__(self, name: str) -> None:
        """Initialise."""
        self.entity_id = "binary_sensor.bedroom_window"
        self._attr_name = name
