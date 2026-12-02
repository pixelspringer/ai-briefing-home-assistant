"""Sunny weather, 8 °C now and up to 14 °C in the afternoon."""

from __future__ import annotations

from datetime import timedelta

from homeassistant.components.weather import (
    Forecast,
    WeatherEntity,
    WeatherEntityFeature,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import UnitOfTemperature
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.util import dt as dt_util

from .data import texts


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Add the weather at home."""
    async_add_entities([FixedWeather(texts(hass)["weather"])])


def _temperature(hour: int) -> float:
    """8 °C until 7 am, 14 °C at 2 pm, cooling down to 6 °C at night."""
    curve = {7: 8, 9: 10, 11: 12, 13: 13, 14: 14, 16: 13, 18: 11, 20: 9, 22: 7}
    return float(next((t for h, t in sorted(curve.items()) if hour <= h), 6))


class FixedWeather(WeatherEntity):
    """Fixed weather with hourly and daily forecast."""

    _attr_condition = "sunny"
    _attr_humidity = 60
    _attr_native_temperature = 8.0
    _attr_native_temperature_unit = UnitOfTemperature.CELSIUS
    _attr_native_wind_speed = 10.0
    _attr_native_wind_speed_unit = "km/h"
    _attr_supported_features = (
        WeatherEntityFeature.FORECAST_DAILY | WeatherEntityFeature.FORECAST_HOURLY
    )
    _attr_unique_id = "home"

    def __init__(self, name: str) -> None:
        """Initialise."""
        self.entity_id = "weather.home"
        self._attr_name = name

    async def async_forecast_hourly(self) -> list[Forecast]:
        """Next 48 hours."""
        start = dt_util.now().replace(minute=0, second=0, microsecond=0)
        return [
            Forecast(
                datetime=(at := start + timedelta(hours=i)).isoformat(),
                condition="sunny" if 6 <= at.hour < 20 else "clear-night",
                native_temperature=_temperature(at.hour),
                precipitation_probability=0,
            )
            for i in range(1, 49)
        ]

    async def async_forecast_daily(self) -> list[Forecast]:
        """Next 7 days."""
        today = dt_util.start_of_local_day()
        return [
            Forecast(
                datetime=(today + timedelta(days=i)).isoformat(),
                condition="sunny",
                native_temperature=14.0,
                native_templow=6.0,
                precipitation_probability=0,
            )
            for i in range(7)
        ]
