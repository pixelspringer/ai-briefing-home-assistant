"""Collect raw data for a briefing from arbitrary entities.

Calendars, weather and to-do lists get special treatment (events, forecast,
open items within the time window); every other entity contributes its
current state, unit and a few short attributes.
"""

from __future__ import annotations

import asyncio
from collections import Counter
from datetime import date, datetime, timedelta
import logging
import math
from typing import Any

from homeassistant.components.weather.const import WeatherEntityFeature
from homeassistant.const import ATTR_FRIENDLY_NAME, ATTR_UNIT_OF_MEASUREMENT
from homeassistant.core import HomeAssistant, ServiceResponse
from homeassistant.exceptions import HomeAssistantError
from homeassistant.util import dt as dt_util

from .const import DAYPARTS
from .prompt import translate_condition

_LOGGER = logging.getLogger(__name__)

_MAX_EVENTS = 8
_MAX_TODO_ITEMS = 10
_MAX_ATTRIBUTES = 6
_MAX_ATTRIBUTE_LENGTH = 60

# Attributes that never help the briefing (noise, internals, location data)
_SKIPPED_ATTRIBUTES = frozenset(
    {
        ATTR_FRIENDLY_NAME,
        ATTR_UNIT_OF_MEASUREMENT,
        "assumed_state",
        "attribution",
        "color_mode",
        "editable",
        "entity_picture",
        "gps_accuracy",
        "icon",
        "latitude",
        "longitude",
        "options",
        "restored",
        "source",
        "state_class",
        "supported_color_modes",
        "supported_features",
    }
)


def friendly_name(hass: HomeAssistant, entity_id: str) -> str:
    """Return the friendly name of an entity or a readable fallback."""
    state = hass.states.get(entity_id)
    if state is not None and state.attributes.get(ATTR_FRIENDLY_NAME):
        return str(state.attributes[ATTR_FRIENDLY_NAME])
    return entity_id.split(".", 1)[-1].replace("_", " ").title()


def daypart(now: datetime) -> str:
    """Part of the day for a local time (morning, midday, evening, night)."""
    hour = dt_util.as_local(now).hour
    current = DAYPARTS[-1][1]
    for start, name in DAYPARTS:
        if hour >= start:
            current = name
    return current


def _round(value: Any, digits: int = 1) -> float | int | None:
    try:
        number = float(value)
    except TypeError, ValueError:
        return None
    if not math.isfinite(number):
        return None
    rounded = round(number, digits)
    return int(rounded) if float(rounded).is_integer() else rounded


def _response_items(
    response: ServiceResponse, entity_id: str, key: str
) -> list[dict[str, Any]]:
    """Dicts listed under response[entity_id][key] of an entity service."""
    result = (response or {}).get(entity_id)
    values = result.get(key) if isinstance(result, dict) else None
    if not isinstance(values, list):
        return []
    return [value for value in values if isinstance(value, dict)]


def _parse_aware_datetime(value: Any) -> datetime | None:
    """Parse an ISO timestamp, treating values without time zone as local time.

    Args:
        value: The raw timestamp, converted to a string before parsing.

    Returns:
        An aware datetime, or None if the value cannot be parsed.
    """
    parsed = dt_util.parse_datetime(str(value))
    if parsed is not None and parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=dt_util.get_default_time_zone())
    return parsed


def _parse_event_time(value: Any) -> tuple[datetime, bool]:
    """Parse a calendar event start/end into an aware datetime + all-day flag."""
    if isinstance(value, dict):
        value = value.get("dateTime") or value.get("date")
    text = str(value)
    if len(text) == 10:
        day = date.fromisoformat(text)
        return dt_util.start_of_local_day(day), True
    parsed = _parse_aware_datetime(text)
    if parsed is None:
        raise ValueError(f"Unparseable event time: {value}")
    return parsed, False


def _normalise_event(raw: dict[str, Any], now: datetime) -> dict[str, Any] | None:
    try:
        start, all_day = _parse_event_time(raw.get("start"))
        end, _ = _parse_event_time(raw.get("end") or raw.get("start"))
    except ValueError, TypeError:
        return None
    if all_day and end <= start:
        # The end of an all-day event is exclusive; missing means one day
        end = dt_util.start_of_local_day(start.date() + timedelta(days=1))
    if end <= now:
        return None
    event = {
        "summary": (raw.get("summary") or "").strip(),
        "start": start.date().isoformat() if all_day else start.isoformat(),
        "end": end.date().isoformat() if all_day else end.isoformat(),
        "all_day": all_day,
        "_sort": start,
    }
    if raw.get("location"):
        event["location"] = str(raw["location"]).strip()
    return event


async def _collect_calendar(
    hass: HomeAssistant, entity_id: str, now: datetime, hours: int
) -> dict[str, Any]:
    item: dict[str, Any] = {
        "entity_id": entity_id,
        "domain": "calendar",
        "name": friendly_name(hass, entity_id),
        "lookahead_hours": hours,
        "events": [],
    }
    if hass.states.get(entity_id) is None:
        return item
    try:
        response = await hass.services.async_call(
            "calendar",
            "get_events",
            {
                "entity_id": [entity_id],
                "start_date_time": now.isoformat(),
                "end_date_time": (now + timedelta(hours=hours)).isoformat(),
            },
            blocking=True,
            return_response=True,
        )
    except HomeAssistantError as err:
        _LOGGER.warning("Could not fetch events of %s: %s", entity_id, err)
        return item
    events = [
        ev
        for raw in _response_items(response, entity_id, "events")
        if (ev := _normalise_event(raw, now)) is not None
    ]
    seen: set[tuple[str, str]] = set()
    for ev in sorted(events, key=lambda e: e["_sort"]):
        key = (ev["summary"].lower(), ev["start"])
        ev.pop("_sort", None)
        if key not in seen:
            seen.add(key)
            item["events"].append(ev)
    item["events"] = item["events"][:_MAX_EVENTS]
    return item


async def _get_forecast(
    hass: HomeAssistant, entity_id: str, forecast_type: str
) -> list[dict[str, Any]]:
    try:
        response = await hass.services.async_call(
            "weather",
            "get_forecasts",
            {"entity_id": entity_id, "type": forecast_type},
            blocking=True,
            return_response=True,
        )
    except HomeAssistantError as err:
        _LOGGER.debug("Forecast %s for %s failed: %s", forecast_type, entity_id, err)
        return []
    return _response_items(response, entity_id, "forecast")


async def _collect_weather(
    hass: HomeAssistant, entity_id: str, now: datetime, hours: int, language: str
) -> dict[str, Any]:
    item: dict[str, Any] = {
        "entity_id": entity_id,
        "domain": "weather",
        "name": friendly_name(hass, entity_id),
        "window_hours": hours,
    }
    if (state := hass.states.get(entity_id)) is None:
        return item
    end = now + timedelta(hours=hours)
    item["current_condition"] = translate_condition(state.state, language)
    # Whole degrees: tenths would count as a change on almost every run
    item["current_temperature"] = _round(state.attributes.get("temperature"), 0)
    item["temperature_unit"] = state.attributes.get("temperature_unit")
    features = WeatherEntityFeature(
        int(state.attributes.get("supported_features") or 0)
    )

    if features & WeatherEntityFeature.FORECAST_HOURLY:
        hourly = await _get_forecast(hass, entity_id, "hourly")
        in_window = []
        for entry in hourly:
            when = _parse_aware_datetime(entry.get("datetime"))
            if when is not None and now - timedelta(hours=1) <= when <= end:
                in_window.append(entry)
        if in_window:
            temps = [
                t for i in in_window if (t := _round(i.get("temperature"))) is not None
            ]
            probs = [
                p
                for i in in_window
                if (p := _round(i.get("precipitation_probability"))) is not None
            ]
            precip = [
                p
                for i in in_window
                if (p := _round(i.get("precipitation"))) is not None
            ]
            conditions = Counter(
                i.get("condition") for i in in_window if i.get("condition")
            )
            item["window"] = {
                "temp_max": max(temps) if temps else None,
                "temp_min": min(temps) if temps else None,
                "precipitation_probability_max": max(probs) if probs else None,
                "precipitation_total": _round(sum(precip)) if precip else None,
                "conditions": [
                    translate_condition(c, language)
                    for c, _ in conditions.most_common(2)
                ],
            }

    if features & (
        WeatherEntityFeature.FORECAST_DAILY | WeatherEntityFeature.FORECAST_TWICE_DAILY
    ):
        ftype = (
            "daily" if features & WeatherEntityFeature.FORECAST_DAILY else "twice_daily"
        )
        daily = await _get_forecast(hass, entity_id, ftype)
        days = []
        start_day = dt_util.as_local(now).date()
        end_day = dt_util.as_local(end).date()
        for entry in daily:
            when = _parse_aware_datetime(entry.get("datetime"))
            if when is None:
                continue
            day = dt_util.as_local(when).date()
            if not start_day <= day <= end_day:
                continue
            if ftype == "twice_daily" and entry.get("is_daytime") is False:
                continue
            days.append(
                {
                    "date": day.isoformat(),
                    "condition": translate_condition(entry.get("condition"), language),
                    "temp_max": _round(entry.get("temperature")),
                    "temp_min": _round(entry.get("templow")),
                    "precipitation_probability": _round(
                        entry.get("precipitation_probability")
                    ),
                }
            )
        item["days"] = days[:3]

    return item


async def _collect_todo(
    hass: HomeAssistant, entity_id: str, now: datetime, hours: int
) -> dict[str, Any]:
    item: dict[str, Any] = {
        "entity_id": entity_id,
        "domain": "todo",
        "name": friendly_name(hass, entity_id),
        "items": [],
    }
    if hass.states.get(entity_id) is None:
        return item
    try:
        response = await hass.services.async_call(
            "todo",
            "get_items",
            {"entity_id": [entity_id], "status": ["needs_action"]},
            blocking=True,
            return_response=True,
        )
    except HomeAssistantError as err:
        _LOGGER.warning("Could not fetch items of %s: %s", entity_id, err)
        return item
    end = now + timedelta(hours=hours)
    for raw in _response_items(response, entity_id, "items"):
        entry: dict[str, Any] = {"summary": str(raw.get("summary") or "").strip()}
        if due := raw.get("due"):
            # Items due after the time window are listed without a due date
            try:
                due_dt, _ = _parse_event_time(due)
            except ValueError, TypeError:
                due_dt = None
            if due_dt is not None and due_dt <= end:
                entry["due"] = str(due)
        item["items"].append(entry)
    item["items"] = item["items"][:_MAX_TODO_ITEMS]
    return item


def _collect_generic(hass: HomeAssistant, entity_id: str) -> dict[str, Any]:
    item: dict[str, Any] = {
        "entity_id": entity_id,
        "domain": entity_id.split(".", 1)[0],
        "name": friendly_name(hass, entity_id),
    }
    if (state := hass.states.get(entity_id)) is None:
        item["state"] = "unavailable"
        return item
    value: Any = state.state
    unit = state.attributes.get(ATTR_UNIT_OF_MEASUREMENT)
    # Only measurements are rounded; versions or line numbers stay verbatim
    if (unit or state.attributes.get("state_class")) and (
        number := _round(value)
    ) is not None:
        value = number
    item["state"] = value
    if unit:
        item["unit"] = unit
    attributes: dict[str, Any] = {}
    for key, attr in state.attributes.items():
        if len(attributes) >= _MAX_ATTRIBUTES:
            break
        if key in _SKIPPED_ATTRIBUTES or key.endswith("_id") or attr is None:
            continue
        if isinstance(attr, bool) or not isinstance(attr, (str, int, float)):
            continue
        if isinstance(attr, str) and (not attr or len(attr) > _MAX_ATTRIBUTE_LENGTH):
            continue
        if isinstance(attr, float):
            if (rounded := _round(attr)) is None:
                continue
            attributes[key] = rounded
        else:
            attributes[key] = attr
    if attributes:
        item["attributes"] = attributes
    return item


async def _collect_item(
    hass: HomeAssistant,
    entity_id: str,
    *,
    now: datetime,
    window_hours: int,
    lookahead: dict[str, int],
    language: str,
) -> dict[str, Any]:
    domain = entity_id.split(".", 1)[0]
    if domain == "calendar":
        hours = int(lookahead.get(entity_id) or window_hours)
        return await _collect_calendar(hass, entity_id, now, hours)
    if domain == "weather":
        return await _collect_weather(hass, entity_id, now, window_hours, language)
    if domain == "todo":
        return await _collect_todo(hass, entity_id, now, window_hours)
    return _collect_generic(hass, entity_id)


def _mark_shared_events(persons: list[tuple[str, list[dict[str, Any]]]]) -> None:
    """Note on each event which other persons have the same event.

    The same appointment often sits in several personal calendars
    ("Plumber visit"); this tells the AI it is one appointment.
    """
    owners: dict[tuple[str, str], list[str]] = {}
    for name, items in persons:
        for item in items:
            for event in item.get("events") or []:
                key = (event["summary"].lower(), event["start"])
                if name not in owners.setdefault(key, []):
                    owners[key].append(name)
    for name, items in persons:
        for item in items:
            for event in item.get("events") or []:
                key = (event["summary"].lower(), event["start"])
                if others := [o for o in owners[key] if o != name]:
                    event["also"] = others


async def collect_payload(
    hass: HomeAssistant,
    *,
    persons: list[str],
    addressed: list[str],
    person_entities: dict[str, list[str]],
    shared_entities: list[str],
    lookahead: dict[str, int],
    window_hours: int,
    max_chars: int,
    now: datetime,
    language: str,
) -> dict[str, Any]:
    """Collect everything a briefing needs into one serialisable payload."""
    addressed = [p for p in addressed if p in persons] or list(persons)
    groups: list[tuple[str | None, list[str]]] = [
        (person, list(person_entities.get(person) or [])) for person in persons
    ]
    groups.append((None, list(shared_entities)))

    async def _group(entity_ids: list[str]) -> list[dict[str, Any]]:
        return list(
            await asyncio.gather(
                *(
                    _collect_item(
                        hass,
                        eid,
                        now=now,
                        window_hours=window_hours,
                        lookahead=lookahead,
                        language=language,
                    )
                    for eid in entity_ids
                )
            )
        )

    collected = await asyncio.gather(*(_group(ids) for _, ids in groups))
    _mark_shared_events(
        [
            (friendly_name(hass, person), items)
            for (person, _), items in zip(groups, collected, strict=True)
            if person
        ]
    )
    return {
        "now": now.isoformat(),
        "daypart": daypart(now),
        "window_hours": window_hours,
        "max_chars": max_chars,
        "addressed": [friendly_name(hass, p) for p in addressed],
        "others": [friendly_name(hass, p) for p in persons if p not in addressed],
        "groups": [
            {
                "person": person,
                "name": friendly_name(hass, person) if person else None,
                "items": items,
            }
            for (person, _), items in zip(groups, collected, strict=True)
        ],
    }
