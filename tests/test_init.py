"""Tests for setup, generation, scheduling, entities, diagnostics and the action."""

from __future__ import annotations

import asyncio
from datetime import datetime
import json
import logging
from pathlib import Path
from unittest.mock import patch

from freezegun.api import FrozenDateTimeFactory
from homeassistant.components.weather.const import WeatherEntityFeature
from homeassistant.config_entries import ConfigEntryState
from homeassistant.const import STATE_UNAVAILABLE
from homeassistant.core import HomeAssistant, State
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError
from homeassistant.helpers import (
    device_registry as dr,
    entity_registry as er,
    issue_registry as ir,
)
from homeassistant.util import dt as dt_util
import pytest
from pytest_homeassistant_custom_component.common import (
    MockConfigEntry,
    async_fire_time_changed,
    mock_restore_cache,
)
from syrupy.assertion import SnapshotAssertion
from syrupy.filters import props

from custom_components.ai_briefing.const import CONF_CALENDAR_LOOKAHEAD, DOMAIN
from custom_components.ai_briefing.diagnostics import (
    async_get_config_entry_diagnostics,
    async_get_device_diagnostics,
)
from custom_components.ai_briefing.llm import (
    AI_TASK_PREFERENCES,
    default_ai_task_entity,
)
from custom_components.ai_briefing.manager import BriefingManager, schedule_times

from .conftest import FakeBackends, briefing_data, set_default_ai_task, subentry

BEDROOM = "sensor.ai_briefing_schlafzimmer"
JOACHIM = "sensor.ai_briefing_joachim"
MANIFEST = Path(__file__).parents[1] / "custom_components/ai_briefing/manifest.json"


def _local(hour: int, minute: int = 0, day: int = 26) -> datetime:
    return datetime(2026, 10, day, hour, minute, tzinfo=dt_util.get_default_time_zone())


@pytest.fixture(autouse=True)
async def _tz(hass: HomeAssistant) -> None:
    await hass.config.async_update(time_zone="Europe/Berlin", language="de")


async def _setup(hass: HomeAssistant, entry: MockConfigEntry) -> None:
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    assert entry.state is ConfigEntryState.LOADED


def _sid(entry: MockConfigEntry, title: str) -> str:
    return next(s.subentry_id for s in entry.subentries.values() if s.title == title)


def _device(hass: HomeAssistant, entry: MockConfigEntry, title: str) -> dr.DeviceEntry:
    sid = _sid(entry, title)
    return next(
        d
        for d in dr.async_entries_for_config_entry(dr.async_get(hass), entry.entry_id)
        if (DOMAIN, sid) in d.identifiers
    )


async def _run_schedule(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory, when
) -> None:
    freezer.move_to(when)
    async_fire_time_changed(hass, when)
    await hass.async_block_till_done(wait_background_tasks=True)


def test_schedule_times() -> None:
    assert schedule_times("360", "05:00:00") == ([5, 11, 17, 23], [0])
    assert schedule_times("240", "05:00:00") == ([1, 5, 9, 13, 17, 21], [0])
    assert schedule_times("60", "05:15:00") == (list(range(24)), [15])
    assert schedule_times("30", "05:10:00") == (list(range(24)), [10, 40])
    assert schedule_times("1440", "05:30:00") == ([5], [30])


async def test_entities_per_briefing(
    hass: HomeAssistant, mock_entry: MockConfigEntry, backends: FakeBackends
) -> None:
    await _setup(hass, mock_entry)
    states = {s.entity_id for s in hass.states.async_all() if "briefing" in s.entity_id}
    assert BEDROOM in states
    assert JOACHIM in states
    assert (
        len([s for s in states if s.startswith("sensor.ai_briefing_schlafzimmer")]) == 2
    )
    assert (
        len([s for s in states if s.startswith("button.ai_briefing_schlafzimmer")]) == 1
    )
    assert not any("current" in s for s in states)

    # Troubleshooting entities are disabled by default
    registry = er.async_get(hass)
    for entity_id in (
        "sensor.ai_briefing_schlafzimmer_prompt",
        "button.ai_briefing_schlafzimmer_datenblock_prufen",
    ):
        entity = registry.async_get(entity_id)
        assert entity is not None
        assert entity.disabled_by is er.RegistryEntryDisabler.INTEGRATION

    devices = dr.async_entries_for_config_entry(dr.async_get(hass), mock_entry.entry_id)
    assert sorted(d.name for d in devices) == [
        "AI Briefing Joachim",
        "AI Briefing Schlafzimmer",
    ]
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    assert {(d.manufacturer, d.model, d.sw_version) for d in devices} == {
        ("Pixelspringer", "AI Briefing", manifest["version"])
    }


@pytest.mark.usefixtures("entity_registry_enabled_by_default")
async def test_generate_via_action(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    backends: FakeBackends,
    freezer: FrozenDateTimeFactory,
) -> None:
    freezer.move_to(_local(7))
    backends.events = {
        "calendar.linda": [
            {
                "summary": "Zahnarzt",
                "start": "2026-10-26T10:00:00+01:00",
                "end": "2026-10-26T11:00:00+01:00",
            },
            {
                "summary": "Schon vorbei",
                "start": "2026-10-26T05:00:00+01:00",
                "end": "2026-10-26T06:00:00+01:00",
            },
            {
                "summary": "Handwerker kommt",
                "start": "2026-10-26T08:00:00+01:00",
                "end": "2026-10-26T09:00:00+01:00",
            },
        ],
        "calendar.joachim": [
            {
                "summary": "Teammeeting",
                "start": "2026-10-26T09:00:00+01:00",
                "end": "2026-10-26T10:00:00+01:00",
            },
            {
                "summary": "Handwerker kommt",
                "start": "2026-10-26T08:00:00+01:00",
                "end": "2026-10-26T09:00:00+01:00",
            },
        ],
        "calendar.family": [
            {"summary": "Papiermüll", "start": "2026-10-26", "end": "2026-10-27"}
        ],
    }
    backends.hourly = [
        {
            "datetime": "2026-10-26T09:00:00+01:00",
            "temperature": 9,
            "condition": "sunny",
            "precipitation_probability": 10,
        },
        {
            "datetime": "2026-10-26T14:00:00+01:00",
            "temperature": 14.2,
            "condition": "sunny",
        },
    ]
    backends.todo_items = {
        "todo.einkauf": [{"summary": "Milch", "status": "needs_action"}]
    }
    backends.answers = [
        "# Guten Morgen, Joachim ☀️\n\nHeute ist es **bewölkt bei 12 °C** ☁️, ein ruhiger Tag."
    ]
    await _setup(hass, mock_entry)

    response = await hass.services.async_call(
        DOMAIN,
        "generate",
        {"entity_id": JOACHIM},
        blocking=True,
        return_response=True,
    )
    assert response["text"] == (
        "# Guten Morgen, Joachim ☀️\n\nHeute ist es **bewölkt bei 12 °C** ☁️, ein ruhiger Tag."
    )
    assert response["plain_text"] == (
        "Guten Morgen, Joachim. Heute ist es bewölkt bei 12 °C, ein ruhiger Tag."
    )
    assert [b["name"] for b in response["briefings"]] == ["Joachim"]

    prompt = backends.prompts[-1]
    assert prompt.startswith("# Rolle\nDu bist ein freundlicher Assistent")
    assert (
        "Sei knapp.\n\nDaten:\nJetzt: Montag, 26.10.2026, 07:00 Uhr (morgens)" in prompt
    )
    assert "Angesprochen: Joachim\nWeitere Personen: Linda" in prompt
    assert (
        "Joachim:\n- Kalender Joachim (nächste 12 Std.): 2 Termine\n"
        "  - heute 08:00 Uhr: Handwerker kommt (auch bei Linda)\n"
        "  - heute 09:00 Uhr: Teammeeting\n"
    ) in prompt
    assert "  - heute 08:00 Uhr: Handwerker kommt (auch bei Joachim)" in prompt
    assert "- Handy-Akku: 45 % (device_class: battery)" in prompt
    assert "latitude" not in prompt
    assert "mdi:battery" not in prompt
    assert "  - heute 10:00 Uhr: Zahnarzt" in prompt
    assert "Schon vorbei" not in prompt
    assert "  - heute (ganztägig): Papiermüll" in prompt
    assert (
        "- Wetter: aktuell teilweise bewölkt, 12 °C; nächste 12 Std.: sonnig, max 14.2 °C"
        in prompt
    )
    assert "- Einkaufsliste: 1 offener Eintrag\n  - Milch" in prompt

    state = hass.states.get(JOACHIM)
    assert state.state == response["text"]
    assert state.attributes["markdown"] == state.state
    assert state.attributes["plain_text"] == response["plain_text"]
    assert state.attributes["addressed"] == ["Joachim"]
    assert hass.states.get(BEDROOM).state == "unknown"

    prompt_sensor = hass.states.get("sensor.ai_briefing_joachim_prompt")
    assert int(prompt_sensor.state) == len(prompt)
    assert prompt_sensor.attributes["data_block"].startswith("Jetzt: Montag")
    assert prompt_sensor.attributes["raw_response"] == state.state
    last_run = hass.states.get("sensor.ai_briefing_joachim_letzter_lauf")
    assert last_run.attributes["result"] == "generated"


async def test_action_without_target_generates_all(
    hass: HomeAssistant, mock_entry: MockConfigEntry, backends: FakeBackends
) -> None:
    await _setup(hass, mock_entry)
    response = await hass.services.async_call(
        DOMAIN, "generate", {}, blocking=True, return_response=True
    )
    assert sorted(b["name"] for b in response["briefings"]) == [
        "Joachim",
        "Schlafzimmer",
    ]
    assert "text" not in response
    assert len(backends.prompts) == 2

    with pytest.raises(ServiceValidationError):
        await hass.services.async_call(
            DOMAIN, "generate", {"entity_id": "person.linda"}, blocking=True
        )


async def test_schedule_skips_unchanged_data(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    backends: FakeBackends,
    freezer: FrozenDateTimeFactory,
) -> None:
    freezer.move_to(
        _local(
            6,
            59,
        )
    )
    backends.events = {
        "calendar.linda": [
            {
                "summary": "Zahnarzt",
                "start": "2026-10-26T08:00:00+01:00",
                "end": "2026-10-26T08:30:00+01:00",
            }
        ]
    }
    await _setup(hass, mock_entry)

    # 07:00 first run of the hourly bedroom briefing
    await _run_schedule(hass, freezer, _local(7))
    assert len(backends.prompts) == 1
    assert hass.states.get(BEDROOM).state.startswith("Guten Morgen")

    # 08:00 same data, still morning -> no AI call
    await _run_schedule(hass, freezer, _local(8))
    assert len(backends.prompts) == 1
    last_run = hass.states.get("sensor.ai_briefing_schlafzimmer_letzter_lauf")
    assert last_run.attributes["result"] == "skipped"
    assert dt_util.parse_datetime(last_run.state) == _local(8)

    # 09:00 appointment is over -> data changed
    await _run_schedule(hass, freezer, _local(9))
    assert len(backends.prompts) == 2
    assert "Zahnarzt" not in backends.prompts[-1]

    # 10:00 unchanged, 11:00 new part of the day -> new text; the 6-hourly
    # briefing (start 05:00) runs for the first time at 11:00 as well
    await _run_schedule(hass, freezer, _local(10))
    assert len(backends.prompts) == 2
    assert hass.states.get(JOACHIM).state == "unknown"
    await _run_schedule(hass, freezer, _local(11))
    assert len(backends.prompts) == 4
    assert all("(mittags)" in p for p in backends.prompts[2:])
    assert hass.states.get(JOACHIM).state.startswith("Guten Morgen")


async def test_button_generates_even_if_unchanged(
    hass: HomeAssistant, mock_entry: MockConfigEntry, backends: FakeBackends
) -> None:
    await _setup(hass, mock_entry)
    for _ in range(2):
        await hass.services.async_call(
            "button",
            "press",
            {"entity_id": "button.ai_briefing_schlafzimmer_erzeugen"},
            blocking=True,
        )
    assert len(backends.prompts) == 2


@pytest.mark.usefixtures("entity_registry_enabled_by_default")
async def test_preview_button_skips_ai(
    hass: HomeAssistant, mock_entry: MockConfigEntry, backends: FakeBackends
) -> None:
    await _setup(hass, mock_entry)
    await hass.services.async_call(
        "button",
        "press",
        {"entity_id": "button.ai_briefing_schlafzimmer_datenblock_prufen"},
        blocking=True,
    )
    assert not backends.prompts
    prompt = hass.states.get("sensor.ai_briefing_schlafzimmer_prompt")
    assert "Angesprochen: Linda, Joachim" in prompt.attributes["data_block"]
    assert prompt.attributes["prompt"].endswith(prompt.attributes["data_block"])
    last_run = hass.states.get("sensor.ai_briefing_schlafzimmer_letzter_lauf")
    assert last_run.attributes["result"] == "preview"
    assert hass.states.get(BEDROOM).state == "unknown"


async def test_calendar_lookahead(
    hass: HomeAssistant, backends: FakeBackends, freezer: FrozenDateTimeFactory
) -> None:
    freezer.move_to(_local(7))
    data = briefing_data(
        "Flur",
        persons=[],
        addressed=[],
        person_entities={},
        shared_entities=["calendar.family", "calendar.birthdays"],
        **{CONF_CALENDAR_LOOKAHEAD: {"calendar.birthdays": 168}},
    )
    backends.events = {
        "calendar.birthdays": [
            {"summary": "Oma (80)", "start": "2026-10-30", "end": "2026-10-31"}
        ]
    }
    entry = MockConfigEntry(
        domain=DOMAIN,
        options={"ai_task_entity": "ai_task.test"},
        subentries_data=[subentry(data)],
    )
    await _setup(hass, entry)
    await hass.services.async_call(DOMAIN, "generate", {}, blocking=True)
    ends = {r["entity_id"][0]: r["end_date_time"][:16] for r in backends.event_requests}
    assert ends == {
        "calendar.family": "2026-10-26T19:00",
        "calendar.birthdays": "2026-11-02T07:00",
    }
    prompt = backends.prompts[-1]
    assert "\nAngesprochen:" not in prompt
    assert (
        "- Geburtstage (nächste 7 Tage): 1 Termin\n  - Freitag 30.10. (ganztägig): Oma (80)"
        in prompt
    )


async def test_forecast_times_without_time_zone_are_local(
    hass: HomeAssistant, backends: FakeBackends, freezer: FrozenDateTimeFactory
) -> None:
    freezer.move_to(_local(7))
    backends.hourly = [
        {"datetime": "2026-10-26T08:00:00", "temperature": 8, "condition": "rainy"}
    ]
    # 23:00 local would be the next day if read as UTC
    backends.daily = [
        {
            "datetime": "2026-10-26T23:00:00",
            "condition": "cloudy",
            "temperature": 11,
            "templow": 5,
        }
    ]
    data = briefing_data(
        "Flur",
        persons=[],
        addressed=[],
        person_entities={},
        shared_entities=["weather.home"],
    )
    entry = MockConfigEntry(
        domain=DOMAIN,
        options={"ai_task_entity": "ai_task.test"},
        subentries_data=[subentry(data)],
    )
    await _setup(hass, entry)
    await hass.services.async_call(DOMAIN, "generate", {}, blocking=True)
    assert (
        "- Wetter: aktuell teilweise bewölkt, 12 °C; "
        "nächste 12 Std.: Regen, max 8 °C, min 8 °C\n"
        "  - heute: bewölkt, max 11 °C, min 5 °C"
    ) in backends.prompts[-1]


async def test_calendar_all_day_events(
    hass: HomeAssistant, backends: FakeBackends, freezer: FrozenDateTimeFactory
) -> None:
    freezer.move_to(_local(7))
    data = briefing_data(
        "Flur",
        persons=[],
        addressed=[],
        person_entities={},
        shared_entities=["calendar.family"],
    )
    backends.events = {
        "calendar.family": [
            # Dict values pass the fake backend like a calendar at a time zone border
            {
                "summary": "Gestern",
                "start": {"date": "2026-10-25"},
                "end": {"date": "2026-10-26"},
            },
            {"summary": "Gestern ohne Ende", "start": "2026-10-25"},
            {"summary": "Ohne Ende", "start": "2026-10-26"},
            {"summary": "Urlaub", "start": "2026-10-20", "end": "2026-11-01"},
        ]
    }
    entry = MockConfigEntry(
        domain=DOMAIN,
        options={"ai_task_entity": "ai_task.test"},
        subentries_data=[subentry(data)],
    )
    await _setup(hass, entry)
    await hass.services.async_call(DOMAIN, "generate", {}, blocking=True)
    prompt = backends.prompts[-1]
    assert "Gestern" not in prompt
    assert (
        "- Familie (nächste 12 Std.): 2 Termine\n"
        "  - heute (ganztägig, bis Samstag 31.10.): Urlaub\n"
        "  - heute (ganztägig): Ohne Ende"
    ) in prompt


async def test_long_text_state_preview(
    hass: HomeAssistant, backends: FakeBackends
) -> None:
    long_text = "Guten Morgen Linda! " + "Heute ist viel los. " * 20
    backends.answers = [long_text]
    entry = MockConfigEntry(
        domain=DOMAIN,
        options={"ai_task_entity": "ai_task.test"},
        subentries_data=[subentry(briefing_data("Lang", max_chars=500))],
    )
    await _setup(hass, entry)
    await hass.services.async_call(DOMAIN, "generate", {}, blocking=True)
    assert len(backends.prompts) == 1  # 419 characters fit, no shortening
    state = hass.states.get("sensor.ai_briefing_lang")
    assert state.attributes["markdown"] == long_text.strip()
    assert state.attributes["char_count"] == len(long_text.strip())
    assert len(state.state) <= 250
    assert state.state.endswith("…")
    assert long_text.startswith(state.state[:-1])


@pytest.mark.usefixtures("entity_registry_enabled_by_default")
async def test_too_long_answer_is_shortened(
    hass: HomeAssistant, mock_entry: MockConfigEntry, backends: FakeBackends
) -> None:
    long_text = "Das ist ein sehr langer Satz. " * 20
    short_text = "Guten Abend Linda und Joachim! Um **19:30 Uhr** ist Kickboxen."
    backends.answers = [long_text, long_text, long_text, short_text]
    backends.ai_extra = {
        "usage": {
            "total_tokens": 42,
            "details": {"cached_tokens": 1.5},
            "model": "test",
            "estimated": True,
        }
    }
    await _setup(hass, mock_entry)

    # retry is still too long -> cut at a sentence boundary
    await hass.services.async_call(
        DOMAIN, "generate", {"entity_id": BEDROOM}, blocking=True
    )
    state = hass.states.get(BEDROOM)
    assert len(state.state) <= 200
    assert state.attributes["truncated"] is True
    assert len(backends.prompts) == 2  # original + shorten retry
    assert backends.task_names == [
        "AI Briefing Schlafzimmer",
        "AI Briefing Schlafzimmer (shorten)",
    ]
    first, retry = backends.prompts
    # the retry repeats the full prompt, so the editable rules still apply
    assert retry.startswith(first)
    assert retry.endswith(
        f"Deine bisherige Antwort:\n{long_text.strip()}\n\nSie hat 599 Zeichen, "
        "erlaubt sind höchstens 200. Schreib das Briefing neu und kürzer."
    )

    # retry fits -> its text (with formatting) is used as is
    await hass.services.async_call(
        DOMAIN, "generate", {"entity_id": BEDROOM}, blocking=True
    )
    state = hass.states.get(BEDROOM)
    assert state.state == short_text
    assert state.attributes["truncated"] is False
    prompt = hass.states.get("sensor.ai_briefing_schlafzimmer_prompt")
    assert prompt.attributes["raw_response"] == long_text
    assert prompt.attributes["shortened_response"] == short_text
    # both calls of this run are billed, numbers are added up
    usage = {
        "total_tokens": 84,
        "details": {"cached_tokens": 3.0},
        "model": "test",
        "estimated": True,
    }
    assert state.attributes["token_usage"] == usage
    last_run = hass.states.get("sensor.ai_briefing_schlafzimmer_letzter_lauf")
    assert last_run.attributes["token_usage"] == usage


async def test_error_keeps_previous_text(
    hass: HomeAssistant, mock_entry: MockConfigEntry, backends: FakeBackends
) -> None:
    await _setup(hass, mock_entry)
    await hass.services.async_call(
        DOMAIN, "generate", {"entity_id": BEDROOM}, blocking=True
    )
    hass.states.async_remove("ai_task.test")
    with pytest.raises(HomeAssistantError) as exc_info:
        await hass.services.async_call(
            DOMAIN, "generate", {"entity_id": BEDROOM}, blocking=True
        )
    assert not isinstance(exc_info.value, ServiceValidationError)
    assert exc_info.value.translation_key == "generation_failed"
    state = hass.states.get(BEDROOM)
    assert state.state.startswith("Guten Morgen")
    assert (
        state.attributes["last_error"]
        == "The AI Task entity ai_task.test is not available"
    )
    last_run = hass.states.get("sensor.ai_briefing_schlafzimmer_letzter_lauf")
    assert last_run.attributes["result"] == "error"
    with pytest.raises(HomeAssistantError) as exc_info:
        await hass.services.async_call(
            "button",
            "press",
            {"entity_id": "button.ai_briefing_schlafzimmer_erzeugen"},
            blocking=True,
        )
    assert exc_info.value.translation_key == "ai_task_unavailable"


async def test_restore_after_restart(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    backends: FakeBackends,
    freezer: FrozenDateTimeFactory,
) -> None:
    freezer.move_to(_local(7, 59))
    mock_restore_cache(
        hass,
        [
            State(
                BEDROOM,
                "Gestern war schön.",
                {
                    "markdown": "Gestern war schön.",
                    "generated_at": "2026-10-26T07:00:00+01:00",
                    "addressed": ["Linda", "Joachim"],
                    "data_hash": "abc",
                },
            ),
            State(
                "sensor.ai_briefing_schlafzimmer_letzter_lauf",
                "2026-10-26T06:00:00+00:00",
                {"result": "error", "duration_seconds": 1.5},
            ),
            State("sensor.ai_briefing_joachim_letzter_lauf", "kein Zeitstempel"),
        ],
    )
    await _setup(hass, mock_entry)
    state = hass.states.get(BEDROOM)
    assert state.state == "Gestern war schön."
    assert state.attributes["addressed"] == ["Linda", "Joachim"]
    last_run = hass.states.get("sensor.ai_briefing_schlafzimmer_letzter_lauf")
    assert last_run.state == "2026-10-26T06:00:00+00:00"
    assert last_run.attributes["result"] == "error"
    assert last_run.attributes["duration_seconds"] == 1.5
    assert last_run.attributes["last_error"] is None
    joachim_run = hass.states.get("sensor.ai_briefing_joachim_letzter_lauf")
    assert joachim_run.state == "unknown"
    assert not backends.prompts
    manager: BriefingManager = mock_entry.runtime_data
    bedroom = manager.states[_sid(mock_entry, "Schlafzimmer")]
    assert bedroom.data_hash == "abc"
    manager.async_restore(bedroom.subentry_id, last_run_at=_local(5), result="x")
    assert bedroom.last_run_at == _local(7)
    assert bedroom.result == "error"


async def test_diagnostics(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    backends: FakeBackends,
    freezer: FrozenDateTimeFactory,
    snapshot: SnapshotAssertion,
) -> None:
    freezer.move_to(_local(7))
    backends.events = {
        "calendar.linda": [
            {
                "summary": "Zahnarzt",
                "start": "2026-10-26T10:00:00+01:00",
                "end": "2026-10-26T11:00:00+01:00",
                "location": "Hauptstraße 1",
            }
        ]
    }
    await _setup(hass, mock_entry)
    await hass.services.async_call(
        DOMAIN, "generate", {"entity_id": BEDROOM}, blocking=True
    )
    result = await async_get_config_entry_diagnostics(hass, mock_entry)
    assert result["ai_task_entity"] == "ai_task.test"
    assert result["global_prompt_mode"] == "default"
    assert result["global_prompt"] == ""
    assert len(result["briefings"]) == 2
    joachim_cfg = result["briefings"][_sid(mock_entry, "Joachim")]["config"]
    assert joachim_cfg["name"] == "**REDACTED**"
    assert joachim_cfg["extra_prompt"] == "**REDACTED**"
    assert joachim_cfg["addressed"] == ["person.joachim"]

    device = _device(hass, mock_entry, "Schlafzimmer")
    result = await async_get_device_diagnostics(hass, mock_entry, device)
    for leaked in (
        "Zahnarzt",
        "Hauptstraße",
        "Schlafzimmer",
        "Kalender Linda",
        "Einkaufsliste",
        "'Linda'",
        "'Joachim'",
    ):
        assert leaked not in str(result)
    assert result == snapshot(
        exclude=props("version", "subentry_id", "duration_seconds")
    )
    # Redaction works on a copy and leaves runtime state untouched
    manager: BriefingManager = mock_entry.runtime_data
    raw_groups = manager.states[_sid(mock_entry, "Schlafzimmer")].raw_payload["groups"]
    assert raw_groups[0]["name"] == "Linda"


@pytest.mark.parametrize(
    "identifier", [(DOMAIN, "unknown"), ("other_domain", "device")]
)
async def test_device_diagnostics_without_briefing(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    backends: FakeBackends,
    identifier: tuple[str, str],
) -> None:
    await _setup(hass, mock_entry)
    device = dr.async_get(hass).async_get_or_create(
        config_entry_id=mock_entry.entry_id, identifiers={identifier}
    )
    result = await async_get_device_diagnostics(hass, mock_entry, device)
    assert result["briefing"] is None
    assert result["ai_task_entity"] == "ai_task.test"


async def test_diagnostics_redacts_generic_states_and_custom_prompt(
    hass: HomeAssistant,
    backends: FakeBackends,
    freezer: FrozenDateTimeFactory,
    caplog: pytest.LogCaptureFixture,
) -> None:
    freezer.move_to(_local(7))
    hass.states.async_set(
        "sensor.adresse",
        "Musterstraße 12",
        {
            "friendly_name": "Wohnadresse",
            "device_class": "enum",
            "street": "Musterstraße 12",
            "accuracy": 5,
        },
    )
    hass.states.async_set("lock.haustuer", "locked", {"friendly_name": "Haustür"})
    backends.todo_items = {
        "todo.einkauf": [{"summary": "Geschenk für Linda", "due": "2026-10-26"}]
    }
    data = briefing_data(
        "Linda",
        persons=["person.linda"],
        addressed=["person.linda"],
        person_entities={},
        shared_entities=["todo.einkauf", "sensor.adresse", "lock.haustuer"],
    )
    entry = MockConfigEntry(
        domain=DOMAIN,
        options={
            "ai_task_entity": "ai_task.test",
            "global_prompt": "Geheimer Familien-Prompt",
        },
        subentries_data=[subentry(data)],
    )
    await _setup(hass, entry)
    with caplog.at_level(logging.DEBUG, logger="custom_components.ai_briefing"):
        await hass.services.async_call(DOMAIN, "generate", {}, blocking=True)
    assert "Generating briefing 'Linda' via ai_task.test" in caplog.text
    for leaked in (
        "Musterstraße",
        "Geschenk",
        "Geheimer Familien-Prompt",
        "Guten Morgen Linda",
    ):
        assert leaked not in caplog.text

    result = await async_get_config_entry_diagnostics(hass, entry)
    assert result["global_prompt_mode"] == "custom"
    assert result["global_prompt"] == "**REDACTED**"
    for leaked in (
        "Musterstraße",
        "Wohnadresse",
        "Haustür",
        "Geschenk",
        "Geheimer Familien-Prompt",
    ):
        assert leaked not in str(result)

    briefing = result["briefings"][_sid(entry, "Linda")]
    groups = briefing["state"]["raw_payload"]["groups"]
    assert groups[0] == {"person": "person.linda", "name": "**REDACTED**", "items": []}
    todo_item, address_item, lock_item = groups[1]["items"]
    assert todo_item["items"] == [{"summary": "**REDACTED**", "due": "2026-10-26"}]
    assert address_item == {
        "entity_id": "sensor.adresse",
        "domain": "sensor",
        "name": "**REDACTED**",
        "state": "**REDACTED**",
        "attributes": {
            "device_class": "enum",
            "street": "**REDACTED**",
            "accuracy": 5,
        },
    }
    assert lock_item == {
        "entity_id": "lock.haustuer",
        "domain": "lock",
        "name": "**REDACTED**",
        "state": "locked",
    }


async def test_generic_states_keep_text_and_drop_non_finite_numbers(
    hass: HomeAssistant, backends: FakeBackends, freezer: FrozenDateTimeFactory
) -> None:
    freezer.move_to(_local(7))
    for entity_id, state, attributes in (
        ("sensor.version", "2026.10", {}),
        ("sensor.linie", "04", {}),
        ("sensor.strom", "123.456", {"state_class": "measurement"}),
        ("sensor.kaputt", "nan", {"unit_of_measurement": "°C"}),
        ("sensor.zaehler", "12.34", {"ratio": float("inf"), "level": 2.25}),
    ):
        hass.states.async_set(entity_id, state, attributes)
    entities = [
        "sensor.version",
        "sensor.linie",
        "sensor.handy_akku",
        "sensor.strom",
        "sensor.kaputt",
        "sensor.zaehler",
    ]
    data = briefing_data(
        "Linda",
        persons=["person.linda"],
        addressed=["person.linda"],
        person_entities={},
        shared_entities=entities,
    )
    entry = MockConfigEntry(
        domain=DOMAIN,
        options={"ai_task_entity": "ai_task.test"},
        subentries_data=[subentry(data)],
    )
    await _setup(hass, entry)
    await hass.services.async_call(DOMAIN, "generate", {}, blocking=True)

    manager: BriefingManager = entry.runtime_data
    payload = manager.states[_sid(entry, "Linda")].raw_payload
    items = {item["entity_id"]: item for item in payload["groups"][1]["items"]}
    assert [items[entity_id]["state"] for entity_id in entities] == [
        "2026.10",
        "04",
        45,
        123.5,
        "nan",
        "12.34",
    ]
    assert "state_class" not in str(items["sensor.strom"])
    assert items["sensor.zaehler"]["attributes"] == {"level": 2.2}
    json.dumps(payload, allow_nan=False)
    result = await async_get_config_entry_diagnostics(hass, entry)
    json.dumps(result, allow_nan=False)


async def test_unload(
    hass: HomeAssistant, mock_entry: MockConfigEntry, backends: FakeBackends
) -> None:
    await _setup(hass, mock_entry)
    assert await hass.config_entries.async_unload(mock_entry.entry_id)
    assert mock_entry.state is ConfigEntryState.NOT_LOADED


async def test_unload_cancels_scheduled_run(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    backends: FakeBackends,
    freezer: FrozenDateTimeFactory,
) -> None:
    freezer.move_to(_local(6, 59))
    backends.hold = asyncio.Event()
    await _setup(hass, mock_entry)
    freezer.move_to(_local(7))
    async_fire_time_changed(hass, _local(7))
    await backends.waiting.wait()

    assert await hass.config_entries.async_unload(mock_entry.entry_id)
    assert backends.cancelled == 1


async def test_changed_prompt_regenerates_after_reload(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    backends: FakeBackends,
    freezer: FrozenDateTimeFactory,
) -> None:
    freezer.move_to(_local(6, 59))
    await _setup(hass, mock_entry)
    await _run_schedule(hass, freezer, _local(7))
    assert len(backends.prompts) == 1

    # The restored fingerprint still matches after a plain reload
    assert await hass.config_entries.async_reload(mock_entry.entry_id)
    await hass.async_block_till_done()
    await _run_schedule(hass, freezer, _local(8))
    assert len(backends.prompts) == 1

    hass.config_entries.async_update_entry(
        mock_entry, options={**mock_entry.options, "global_prompt": "Sei witzig."}
    )
    await hass.async_block_till_done()
    await _run_schedule(hass, freezer, _local(9))
    assert len(backends.prompts) == 2
    assert backends.prompts[-1].startswith("Sei witzig.")


async def test_unexpected_error_is_recorded(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    backends: FakeBackends,
    freezer: FrozenDateTimeFactory,
    caplog: pytest.LogCaptureFixture,
) -> None:
    freezer.move_to(_local(6, 59))
    await _setup(hass, mock_entry)
    with patch(
        "custom_components.ai_briefing.manager.collect_payload",
        side_effect=KeyError("boom"),
    ):
        await _run_schedule(hass, freezer, _local(7))
        await _run_schedule(hass, freezer, _local(8))
        with pytest.raises(HomeAssistantError, match="KeyError: 'boom'"):
            await hass.services.async_call(
                DOMAIN, "generate", {"entity_id": BEDROOM}, blocking=True
            )
    last_run = hass.states.get("sensor.ai_briefing_schlafzimmer_letzter_lauf")
    assert last_run.attributes["result"] == "error"
    assert last_run.attributes["last_error"] == "Unexpected error: KeyError: 'boom'"
    assert caplog.text.count("Unexpected error in briefing 'Schlafzimmer'") == 1


async def test_ai_task_timeout(
    hass: HomeAssistant, mock_entry: MockConfigEntry, backends: FakeBackends
) -> None:
    backends.hold = asyncio.Event()
    await _setup(hass, mock_entry)
    with (
        patch("custom_components.ai_briefing.llm.AI_TASK_TIMEOUT", 0.01),
        pytest.raises(HomeAssistantError, match=r"did not answer within 0\.01 seconds"),
    ):
        await hass.services.async_call(
            DOMAIN, "generate", {"entity_id": BEDROOM}, blocking=True
        )
    assert backends.cancelled == 1


async def test_action_reports_failed_briefings(
    hass: HomeAssistant, mock_entry: MockConfigEntry, backends: FakeBackends
) -> None:
    backends.answers = ["", "Hallo zusammen."]
    await _setup(hass, mock_entry)
    response = await hass.services.async_call(
        DOMAIN, "generate", {}, blocking=True, return_response=True
    )
    results = {b["name"]: b for b in response["briefings"]}
    assert results["Schlafzimmer"]["error"] == "The AI Task returned an empty answer"
    assert results["Schlafzimmer"]["text"] is None
    assert results["Joachim"]["error"] is None
    assert results["Joachim"]["text"] == "Hallo zusammen."

    hass.states.async_remove("ai_task.test")
    with pytest.raises(HomeAssistantError) as exc_info:
        await hass.services.async_call(DOMAIN, "generate", {}, blocking=True)
    assert not isinstance(exc_info.value, ServiceValidationError)
    assert "Schlafzimmer: " in str(exc_info.value)
    assert "Joachim: " in str(exc_info.value)


async def test_unavailable_ai_task_warns_once(
    hass: HomeAssistant,
    mock_entry: MockConfigEntry,
    backends: FakeBackends,
    freezer: FrozenDateTimeFactory,
    caplog: pytest.LogCaptureFixture,
) -> None:
    freezer.move_to(_local(6, 59))
    hass.states.async_set("ai_task.test", STATE_UNAVAILABLE)
    await _setup(hass, mock_entry)
    issues = ir.async_get(hass)

    await _run_schedule(hass, freezer, _local(7))
    await _run_schedule(hass, freezer, _local(8))
    assert caplog.text.count("briefings are not generated") == 1
    assert "failed" not in caplog.text
    assert issues.async_get_issue(DOMAIN, "ai_task_unavailable") is not None
    last_run = hass.states.get("sensor.ai_briefing_schlafzimmer_letzter_lauf")
    assert last_run.attributes["result"] == "error"

    hass.states.async_set("ai_task.test", "unknown")
    await _run_schedule(hass, freezer, _local(9))
    assert hass.states.get(BEDROOM).state.startswith("Guten Morgen")
    assert issues.async_get_issue(DOMAIN, "ai_task_unavailable") is None
    assert "AI Task entity ai_task.test recovered" in caplog.text


async def test_default_ai_task_entity_from_ai_task_preferences(
    hass: HomeAssistant,
) -> None:
    # Skipped where the conversation requirements of ai_task are missing
    ai_task = pytest.importorskip("homeassistant.components.ai_task")
    from homeassistant.components.ai_task.const import DATA_PREFERENCES

    assert DATA_PREFERENCES == AI_TASK_PREFERENCES
    preferences = ai_task.AITaskPreferences(hass)
    preferences.gen_data_entity_id = "ai_task.test"
    hass.data[DATA_PREFERENCES] = preferences
    assert default_ai_task_entity(hass) == "ai_task.test"


async def test_default_ai_task_entity(
    hass: HomeAssistant,
    backends: FakeBackends,
    freezer: FrozenDateTimeFactory,
    caplog: pytest.LogCaptureFixture,
) -> None:
    freezer.move_to(_local(6, 59))
    hass.states.async_set("ai_task.other", "unknown")
    entry = MockConfigEntry(
        domain=DOMAIN, options={}, subentries_data=[subentry(briefing_data("Flur"))]
    )
    await _setup(hass, entry)
    issues = ir.async_get(hass)

    # Neither a selected entity nor a default: one warning and a repair issue
    await _run_schedule(hass, freezer, _local(7))
    with pytest.raises(HomeAssistantError, match="No AI Task entity is selected"):
        await hass.services.async_call(DOMAIN, "generate", {}, blocking=True)
    assert caplog.text.count("briefings are not generated") == 1
    assert issues.async_get_issue(DOMAIN, "ai_task_not_set") is not None

    # An unavailable default replaces the issue
    set_default_ai_task(hass, "ai_task.missing")
    await _run_schedule(hass, freezer, _local(8))
    assert issues.async_get_issue(DOMAIN, "ai_task_not_set") is None
    assert issues.async_get_issue(DOMAIN, "ai_task_unavailable") is not None

    # The issue follows another missing default
    set_default_ai_task(hass, "ai_task.gone")
    with pytest.raises(HomeAssistantError):
        await hass.services.async_call(DOMAIN, "generate", {}, blocking=True)
    issue = issues.async_get_issue(DOMAIN, "ai_task_unavailable")
    assert issue.translation_placeholders == {"entity_id": "ai_task.gone"}
    assert caplog.text.count("briefings are not generated") == 3

    set_default_ai_task(hass, "ai_task.test")
    await _run_schedule(hass, freezer, _local(9))
    assert hass.states.get("sensor.ai_briefing_flur").state.startswith("Guten Morgen")
    assert issues.async_get_issue(DOMAIN, "ai_task_unavailable") is None
    assert backends.entity_ids == ["ai_task.test"]

    # Another default writes a new briefing although the data is unchanged
    set_default_ai_task(hass, "ai_task.other")
    await _run_schedule(hass, freezer, _local(10))
    assert backends.entity_ids == ["ai_task.test", "ai_task.other"]

    result = await async_get_config_entry_diagnostics(hass, entry)
    assert result["ai_task_entity"] is None
    assert result["ai_task_entity_used"] == "ai_task.other"


@pytest.mark.usefixtures("entity_registry_enabled_by_default")
async def test_english_briefing_with_all_entity_types(
    hass: HomeAssistant,
    backends: FakeBackends,
    freezer: FrozenDateTimeFactory,
    snapshot: SnapshotAssertion,
) -> None:
    await hass.config.async_update(language="en")
    freezer.move_to(_local(7))
    features = WeatherEntityFeature
    for entity_id, state, attributes in (
        (
            "weather.coast",
            "rainy",
            {
                "friendly_name": "Coast",
                "temperature": 9.6,
                "supported_features": features.FORECAST_TWICE_DAILY,
            },
        ),
        (
            "weather.broken",
            "sunny",
            {"supported_features": features.FORECAST_HOURLY | features.FORECAST_DAILY},
        ),
        ("calendar.broken", "off", {"friendly_name": "Broken calendar"}),
        ("todo.broken", "0", {"friendly_name": "Broken list"}),
        (
            "binary_sensor.window",
            "on",
            {
                "friendly_name": "Window",
                "device_class": "window",
                "editable": True,
                "linked_id": "x",
                "note": None,
                "flag": True,
                "long": "x" * 80,
                "empty": "",
                "level": 3.14159,
                "mode": "auto",
                "a": 1,
                "b": 2,
                "c": 3,
                "d": 4,
            },
        ),
    ):
        hass.states.async_set(entity_id, state, attributes)
    backends.failing = {"weather.broken", "calendar.broken", "todo.broken"}
    backends.events = {
        "calendar.family": [
            {
                "summary": "Dentist",
                "start": {"dateTime": "2026-10-26T10:00:00+01:00"},
                "end": {"dateTime": "2026-10-26T11:00:00+01:00"},
                "location": " Main Street 1 ",
            },
            {
                "summary": "dentist",
                "start": "2026-10-26T10:00:00+01:00",
                "end": "2026-10-26T11:00:00+01:00",
            },
            {
                "summary": "Gym",
                "start": "2026-10-26T18:00:00",
                "end": "2026-10-26T19:00:00",
            },
            {"summary": "Broken", "start": "soon", "end": "later"},
        ]
    }
    backends.hourly = [
        {
            "datetime": "2026-10-26T08:00:00+01:00",
            "temperature": 8,
            "condition": "rainy",
            "precipitation_probability": 80,
            "precipitation": 1.2,
        },
        {
            "datetime": "2026-10-26T12:00:00+01:00",
            "temperature": 11.5,
            "condition": "cloudy",
            "precipitation": 0.4,
        },
        {
            "datetime": "2026-10-27T12:00:00+01:00",
            "temperature": 30,
            "condition": "sunny",
        },
        {"datetime": "invalid", "temperature": 40},
    ]
    backends.daily = [
        {
            "datetime": "2026-10-26T12:00:00+01:00",
            "condition": "rainy",
            "temperature": 12,
            "templow": 6,
            "precipitation_probability": 80,
        },
        {
            "datetime": "2026-10-28T12:00:00+01:00",
            "condition": "sunny",
            "temperature": 20,
        },
        {"datetime": "invalid"},
    ]
    backends.twice_daily = [
        {
            "datetime": "2026-10-26T06:00:00+01:00",
            "is_daytime": True,
            "condition": "windy-variant",
            "temperature": 10,
        },
        {
            "datetime": "2026-10-26T18:00:00+01:00",
            "is_daytime": False,
            "condition": "clear-night",
            "temperature": 4,
        },
    ]
    backends.todo_items = {
        "todo.einkauf": [
            {"summary": "Milk", "due": "2026-10-26"},
            {"summary": "Call the bank", "due": "2026-10-26T15:00:00+01:00"},
            {"summary": "Taxes", "due": "2026-11-30"},
            {"summary": "Someday", "due": "someday"},
        ]
    }
    backends.answers = ["Good morning Linda! Rain until noon."]
    backends.ai_extra = {"usage": {"total_tokens": 42}}
    data = briefing_data(
        "Hall",
        persons=["person.linda", "person.joachim"],
        addressed=["person.linda"],
        person_entities={"person.linda": ["calendar.family", "todo.einkauf"]},
        shared_entities=[
            "weather.home",
            "weather.coast",
            "weather.broken",
            "weather.missing",
            "calendar.broken",
            "calendar.missing",
            "todo.broken",
            "todo.missing",
            "binary_sensor.window",
            "sensor.missing",
        ],
    )
    entry = MockConfigEntry(
        domain=DOMAIN,
        options={"ai_task_entity": "ai_task.test"},
        subentries_data=[subentry(data)],
    )
    await _setup(hass, entry)
    device = _device(hass, entry, "Hall")

    response = await hass.services.async_call(
        DOMAIN,
        "generate",
        {"device_id": device.id},
        blocking=True,
        return_response=True,
    )
    assert response["text"] == "Good morning Linda! Rain until noon."
    assert response["plain_text"] == "Good morning Linda! Rain until noon."
    assert backends.prompts[-1].startswith(
        "# Role\nYou are a friendly smart home assistant"
    )
    assert "# Formatting\nReply in Markdown." in backends.prompts[-1]
    state = hass.states.get("sensor.ai_briefing_hall")
    assert state.attributes["token_usage"] == {"total_tokens": 42}
    prompt = hass.states.get("sensor.ai_briefing_hall_prompt")
    assert prompt.attributes["data_block"] == snapshot
