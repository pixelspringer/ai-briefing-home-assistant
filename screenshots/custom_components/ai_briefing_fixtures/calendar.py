"""Calendars with fixed appointments relative to today."""

from __future__ import annotations

from datetime import date, datetime, time, timedelta

from homeassistant.components.calendar import CalendarEntity, CalendarEvent
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.util import dt as dt_util

from .data import texts


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Add Linda's and Joachim's work calendars and the birthdays."""
    t = texts(hass)
    async_add_entities(
        [
            FixedCalendar(
                "linda_work",
                t["linda_work"],
                [(time(9), 1, t["team_meeting"]), (time(14), 1, t["customer_meeting"])],
            ),
            FixedCalendar(
                "joachim_work", t["joachim_work"], [(time(10), 1, t["dentist"])]
            ),
            FixedCalendar("birthdays", t["birthdays"], [], all_day=[(4, t["grandma"])]),
        ]
    )


class FixedCalendar(CalendarEntity):
    """Appointments at fixed clock times today, all-day events some days ahead."""

    def __init__(
        self,
        key: str,
        name: str,
        timed: list[tuple[time, int, str]],
        all_day: list[tuple[int, str]] | None = None,
    ) -> None:
        """Initialise with (start, hours, title) and (days ahead, title)."""
        self.entity_id = f"calendar.{key}"
        self._attr_unique_id = key
        self._attr_name = name
        self._timed = timed
        self._all_day = all_day or []

    def _events(self) -> list[CalendarEvent]:
        today = dt_util.now().date()
        zone = dt_util.get_default_time_zone()
        events = [
            CalendarEvent(
                start=(start := datetime.combine(today, at, tzinfo=zone)),
                end=start + timedelta(hours=hours),
                summary=summary,
            )
            for at, hours, summary in self._timed
        ]
        events.extend(
            CalendarEvent(
                start=(day := today + timedelta(days=days)),
                end=day + timedelta(days=1),
                summary=summary,
            )
            for days, summary in self._all_day
        )
        return events

    @property
    def event(self) -> CalendarEvent | None:
        """Next or current appointment."""
        now = dt_util.now()
        upcoming = [e for e in self._events() if _end(e.end) > now]
        return min(upcoming, key=lambda e: _end(e.start), default=None)

    async def async_get_events(
        self, hass: HomeAssistant, start_date: datetime, end_date: datetime
    ) -> list[CalendarEvent]:
        """Appointments overlapping the requested range."""
        return [
            e
            for e in self._events()
            if _end(e.start) < end_date and _end(e.end) > start_date
        ]


def _end(value: date | datetime) -> datetime:
    """Datetime of a date or datetime, for comparisons."""
    if isinstance(value, datetime):
        return value
    return dt_util.start_of_local_day(value)
