"""Linda's phone battery at 45 %."""

from __future__ import annotations

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorStateClass,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import PERCENTAGE
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .data import texts


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Add the phone battery."""
    async_add_entities([PhoneBattery(texts(hass)["phone_battery"])])


class PhoneBattery(SensorEntity):
    """Fixed battery level."""

    _attr_device_class = SensorDeviceClass.BATTERY
    _attr_native_unit_of_measurement = PERCENTAGE
    _attr_native_value = 45
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_unique_id = "linda_phone_battery"

    def __init__(self, name: str) -> None:
        """Initialise."""
        self.entity_id = "sensor.linda_phone_battery"
        self._attr_name = name
