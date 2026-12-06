"""Fixtures for AI Briefing tests."""

from __future__ import annotations

import asyncio
from collections.abc import Generator
from datetime import date
from types import SimpleNamespace
from typing import Any
from unittest.mock import PropertyMock, patch

from homeassistant.components.weather.const import WeatherEntityFeature
from homeassistant.core import HomeAssistant, ServiceCall, SupportsResponse
from homeassistant.exceptions import HomeAssistantError
from homeassistant.util import dt as dt_util
import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry
from pytest_homeassistant_custom_component.syrupy import (
    HomeAssistantSnapshotExtension,
)
from syrupy.assertion import SnapshotAssertion

from custom_components.ai_briefing.const import (
    CONF_ADDRESSED,
    CONF_AI_TASK_ENTITY,
    CONF_CALENDAR_LOOKAHEAD,
    CONF_EXTRA_PROMPT,
    CONF_INTERVAL,
    CONF_MAX_CHARS,
    CONF_NAME,
    CONF_PERSON_ENTITIES,
    CONF_PERSONS,
    CONF_SHARED_ENTITIES,
    CONF_START_TIME,
    CONF_WINDOW_HOURS,
    DOMAIN,
    SUBENTRY_BRIEFING,
)
from custom_components.ai_briefing.llm import AI_TASK_PREFERENCES


@pytest.fixture(autouse=True)
def auto_enable_custom_integrations(enable_custom_integrations):
    """Enable custom integrations in all tests."""
    return


@pytest.fixture
def snapshot(snapshot: SnapshotAssertion) -> SnapshotAssertion:
    """Store snapshots in tests/snapshots with every supported HA version.

    Older releases of pytest-homeassistant-custom-component do not apply
    their snapshot extension to custom integrations.
    """
    return snapshot.use_extension(HomeAssistantSnapshotExtension)


@pytest.fixture
def entity_registry_enabled_by_default() -> Generator[None]:
    """Enable the entities that are disabled by default."""
    with patch(
        "homeassistant.helpers.entity.Entity.entity_registry_enabled_default",
        new_callable=PropertyMock,
        return_value=True,
    ):
        yield


def set_default_ai_task(hass: HomeAssistant, entity_id: str | None) -> None:
    """Set the default AI Task entity of the AI suggestions settings."""
    hass.data[AI_TASK_PREFERENCES] = SimpleNamespace(gen_data_entity_id=entity_id)


def briefing_data(name: str, **extra: Any) -> dict[str, Any]:
    """Data of a briefing subentry."""
    return {
        CONF_NAME: name,
        CONF_PERSONS: ["person.linda", "person.joachim"],
        CONF_ADDRESSED: ["person.linda", "person.joachim"],
        CONF_PERSON_ENTITIES: {
            "person.linda": ["calendar.linda"],
            "person.joachim": ["calendar.joachim", "sensor.handy_akku"],
        },
        CONF_SHARED_ENTITIES: ["calendar.family", "weather.home", "todo.einkauf"],
        CONF_CALENDAR_LOOKAHEAD: {},
        CONF_EXTRA_PROMPT: "",
        CONF_MAX_CHARS: 200,
        CONF_WINDOW_HOURS: 12,
        CONF_INTERVAL: "60",
        CONF_START_TIME: "05:00:00",
        **extra,
    }


def subentry(data: dict[str, Any]) -> dict[str, Any]:
    """Subentry definition for MockConfigEntry."""
    return {
        "data": data,
        "subentry_type": SUBENTRY_BRIEFING,
        "title": data[CONF_NAME],
        "unique_id": data[CONF_NAME].lower(),
    }


@pytest.fixture
def mock_entry() -> MockConfigEntry:
    """A configured AI Briefing entry with two briefings."""
    return MockConfigEntry(
        domain=DOMAIN,
        title="AI Briefing",
        data={},
        options={CONF_AI_TASK_ENTITY: "ai_task.test"},
        subentries_data=[
            subentry(briefing_data("Schlafzimmer")),
            subentry(
                briefing_data(
                    "Joachim",
                    **{
                        CONF_ADDRESSED: ["person.joachim"],
                        CONF_EXTRA_PROMPT: "Sei knapp.",
                        CONF_INTERVAL: "360",
                    },
                )
            ),
        ],
    )


class FakeBackends:
    """Fake calendar / weather / todo / ai_task services."""

    def __init__(self) -> None:
        self.events: dict[str, list[dict[str, Any]]] = {}
        self.event_requests: list[dict[str, Any]] = []
        self.hourly: list[dict[str, Any]] = []
        self.daily: list[dict[str, Any]] = []
        self.twice_daily: list[dict[str, Any]] = []
        self.todo_items: dict[str, list[dict[str, Any]]] = {}
        self.answers: list[str] = ["Guten Morgen Linda und Joachim! Ein ruhiger Tag."]
        self.prompts: list[str] = []
        self.task_names: list[str] = []
        self.entity_ids: list[str | None] = []
        # Entities whose calendar / weather / todo service call fails
        self.failing: set[str] = set()
        # Extra keys of the AI Task response, e.g. token usage
        self.ai_extra: dict[str, Any] = {}
        # When set, the AI Task waits for it (hanging provider)
        self.hold: asyncio.Event | None = None
        self.waiting = asyncio.Event()
        self.cancelled = 0

    def check(self, entity_ids: str | list[str]) -> None:
        ids = [entity_ids] if isinstance(entity_ids, str) else entity_ids
        if self.failing.intersection(ids):
            raise HomeAssistantError("Service unavailable")


@pytest.fixture
async def backends(hass: HomeAssistant) -> FakeBackends:
    """Register fake services and states."""
    fake = FakeBackends()

    hass.states.async_set("person.linda", "home", {"friendly_name": "Linda"})
    hass.states.async_set("person.joachim", "home", {"friendly_name": "Joachim"})
    for cal, name in (
        ("calendar.linda", "Kalender Linda"),
        ("calendar.joachim", "Kalender Joachim"),
        ("calendar.family", "Familie"),
        ("calendar.birthdays", "Geburtstage"),
    ):
        hass.states.async_set(cal, "off", {"friendly_name": name})
    hass.states.async_set(
        "weather.home",
        "partlycloudy",
        {
            "friendly_name": "Wetter",
            "temperature": 12.3,
            "temperature_unit": "°C",
            "supported_features": WeatherEntityFeature.FORECAST_DAILY
            | WeatherEntityFeature.FORECAST_HOURLY,
        },
    )
    hass.states.async_set(
        "sensor.handy_akku",
        "45",
        {
            "friendly_name": "Handy-Akku",
            "unit_of_measurement": "%",
            "device_class": "battery",
            "icon": "mdi:battery",
            "latitude": 52.1,
        },
    )
    hass.states.async_set("todo.einkauf", "2", {"friendly_name": "Einkaufsliste"})
    hass.states.async_set("ai_task.test", "unknown")

    def _as_dt(value: Any):
        if not isinstance(value, str):
            return None
        if len(value) == 10:
            return dt_util.start_of_local_day(date.fromisoformat(value))
        parsed = dt_util.parse_datetime(value)
        if parsed is not None and parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=dt_util.get_default_time_zone())
        return parsed

    def _overlaps(event: dict[str, Any], start, end) -> bool:
        ev_start, ev_end = _as_dt(event["start"]), _as_dt(event.get("end"))
        # Malformed events are passed through to test the parser
        return ev_start is None or ev_end is None or (ev_start < end and ev_end > start)

    async def get_events(call: ServiceCall):
        fake.check(call.data["entity_id"])
        fake.event_requests.append(dict(call.data))
        start = _as_dt(call.data["start_date_time"])
        end = _as_dt(call.data["end_date_time"])
        return {
            eid: {
                "events": [
                    ev for ev in fake.events.get(eid, []) if _overlaps(ev, start, end)
                ]
            }
            for eid in call.data["entity_id"]
        }

    async def get_forecasts(call: ServiceCall):
        fake.check(call.data["entity_id"])
        forecast = {
            "hourly": fake.hourly,
            "daily": fake.daily,
            "twice_daily": fake.twice_daily,
        }[call.data["type"]]
        eid = call.data["entity_id"]
        eid = eid[0] if isinstance(eid, list) else eid
        return {eid: {"forecast": forecast}}

    async def get_items(call: ServiceCall):
        fake.check(call.data["entity_id"])
        return {
            eid: {"items": fake.todo_items.get(eid, [])}
            for eid in call.data["entity_id"]
        }

    async def generate_data(call: ServiceCall):
        fake.prompts.append(call.data["instructions"])
        fake.task_names.append(call.data["task_name"])
        fake.entity_ids.append(call.data.get("entity_id"))
        if fake.hold is not None:
            fake.waiting.set()
            try:
                await fake.hold.wait()
            except asyncio.CancelledError:
                fake.cancelled += 1
                raise
        answer = fake.answers.pop(0) if len(fake.answers) > 1 else fake.answers[0]
        return {"conversation_id": "x", "data": answer, **fake.ai_extra}

    for domain, service, handler in (
        ("calendar", "get_events", get_events),
        ("weather", "get_forecasts", get_forecasts),
        ("todo", "get_items", get_items),
        ("ai_task", "generate_data", generate_data),
    ):
        hass.services.async_register(
            domain, service, handler, supports_response=SupportsResponse.ONLY
        )
    return fake
