"""Tests for the config, options and briefing subentry flows."""

from __future__ import annotations

from typing import Any

from homeassistant import config_entries
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.helpers import device_registry as dr
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.ai_briefing.const import (
    DEFAULT_EXTRA_PROMPT_EN,
    DEFAULT_GLOBAL_PROMPT_EN,
    DOCS_PROMPT_URL_EN,
    DOMAIN,
    PROMPT_MODE_CUSTOM,
    PROMPT_MODE_DEFAULT,
    PROMPT_MODE_NONE,
    SUBENTRY_BRIEFING,
)

from .conftest import FakeBackends, set_default_ai_task


def suggested_values(result: Any) -> dict[str, Any]:
    """Suggested values of the form fields, by field name."""
    return {
        str(key): key.description["suggested_value"]
        for key in result["data_schema"].schema
        if key.description and "suggested_value" in key.description
    }


async def test_config_flow(hass: HomeAssistant, backends: FakeBackends) -> None:
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "user"
    assert set(result["data_schema"].schema) == {
        "ai_task_entity",
        "global_prompt_mode",
        "global_prompt",
    }
    assert result["description_placeholders"] == {"prompt_docs_url": DOCS_PROMPT_URL_EN}

    # Without an entity, Home Assistant needs a default AI Task entity
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"global_prompt": "Sei witzig."}
    )
    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == {"ai_task_entity": "ai_task_required"}

    # Custom mode requires non-empty text
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"],
        {
            "ai_task_entity": "ai_task.test",
            "global_prompt_mode": PROMPT_MODE_CUSTOM,
            "global_prompt": "   ",
        },
    )
    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == {"global_prompt": "prompt_required"}

    result = await hass.config_entries.flow.async_configure(
        result["flow_id"],
        {
            "ai_task_entity": "ai_task.test",
            "global_prompt_mode": PROMPT_MODE_DEFAULT,
            "global_prompt": "  ",
        },
    )
    await hass.async_block_till_done()
    assert result["type"] is FlowResultType.CREATE_ENTRY
    entry = result["result"]
    assert entry.options == {"ai_task_entity": "ai_task.test"}
    assert entry.runtime_data.global_prompt == DEFAULT_GLOBAL_PROMPT_EN
    assert not entry.subentries


async def test_config_flow_with_default_ai_task(
    hass: HomeAssistant, backends: FakeBackends
) -> None:
    set_default_ai_task(hass, "ai_task.test")
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {})
    await hass.async_block_till_done()
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["result"].options == {}
    assert result["result"].runtime_data.ai_task_entity_used == "ai_task.test"


async def test_single_instance(
    hass: HomeAssistant, mock_entry: MockConfigEntry, backends: FakeBackends
) -> None:
    mock_entry.add_to_hass(hass)
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "single_instance_allowed"


async def test_options_flow(
    hass: HomeAssistant, mock_entry: MockConfigEntry, backends: FakeBackends
) -> None:
    mock_entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(mock_entry.entry_id)
    await hass.async_block_till_done()

    result = await hass.config_entries.options.async_init(mock_entry.entry_id)
    assert result["step_id"] == "init"
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {"global_prompt": "Sei witzig."}
    )
    assert result["errors"] == {"ai_task_entity": "ai_task_required"}
    result = await hass.config_entries.options.async_configure(
        result["flow_id"],
        {"ai_task_entity": "ai_task.other", "global_prompt": "Sei witzig."},
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    await hass.async_block_till_done()
    assert mock_entry.options == {
        "ai_task_entity": "ai_task.other",
        "global_prompt": "Sei witzig.",
    }
    assert mock_entry.runtime_data.global_prompt == "Sei witzig."

    # Switching the dropdown back to default resets the custom prompt
    result = await hass.config_entries.options.async_init(mock_entry.entry_id)
    result = await hass.config_entries.options.async_configure(
        result["flow_id"],
        {
            "ai_task_entity": "ai_task.other",
            "global_prompt_mode": PROMPT_MODE_DEFAULT,
            "global_prompt": "Sei witzig.",
        },
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    await hass.async_block_till_done()
    assert mock_entry.options == {"ai_task_entity": "ai_task.other"}
    assert mock_entry.runtime_data.global_prompt == DEFAULT_GLOBAL_PROMPT_EN


async def test_add_briefing(
    hass: HomeAssistant, mock_entry: MockConfigEntry, backends: FakeBackends
) -> None:
    mock_entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(mock_entry.entry_id)
    await hass.async_block_till_done()

    result = await hass.config_entries.subentries.async_init(
        (mock_entry.entry_id, SUBENTRY_BRIEFING),
        context={"source": config_entries.SOURCE_USER},
    )
    assert result["step_id"] == "basics"
    result = await hass.config_entries.subentries.async_configure(
        result["flow_id"], {"name": " ", "persons": []}
    )
    assert result["errors"] == {"name": "name_required"}
    result = await hass.config_entries.subentries.async_configure(
        result["flow_id"], {"name": "schlafzimmer", "persons": []}
    )
    assert result["errors"] == {"name": "name_exists"}
    result = await hass.config_entries.subentries.async_configure(
        result["flow_id"],
        {"name": "Büro", "persons": ["person.joachim", "person.linda"]},
    )

    assert result["step_id"] == "addressing"
    options = result["data_schema"].schema["addressed"].config["options"]
    assert [o["label"] for o in options] == ["Joachim", "Linda"]
    result = await hass.config_entries.subentries.async_configure(
        result["flow_id"], {"addressed": ["person.joachim"]}
    )

    assert result["step_id"] == "entities"
    assert set(result["data_schema"].schema) == {
        "Joachim",
        "Linda",
        "shared_entities",
    }
    result = await hass.config_entries.subentries.async_configure(
        result["flow_id"],
        {
            "Joachim": ["calendar.joachim", "sensor.handy_akku"],
            "Linda": ["calendar.linda"],
            "shared_entities": ["calendar.birthdays", "weather.home"],
        },
    )

    assert result["step_id"] == "lookahead"
    assert set(result["data_schema"].schema) == {
        "Kalender Joachim",
        "Kalender Linda",
        "Geburtstage",
    }
    result = await hass.config_entries.subentries.async_configure(
        result["flow_id"],
        {
            "Geburtstage": {"days": 7, "hours": 0, "minutes": 0},
            "Kalender Linda": {"days": 0, "hours": 0, "minutes": 0},
            "Kalender Joachim": {"minutes": 20},
        },
    )

    assert result["step_id"] == "text"
    result = await hass.config_entries.subentries.async_configure(
        result["flow_id"],
        {
            "extra_prompt_mode": PROMPT_MODE_CUSTOM,
            "extra_prompt": "   ",
            "max_chars": 150.0,
            "window_hours": 10.0,
            "interval": "240",
            "start_time": "06:00:00",
        },
    )
    assert result["errors"] == {"extra_prompt": "prompt_required"}

    result = await hass.config_entries.subentries.async_configure(
        result["flow_id"],
        {
            "extra_prompt_mode": PROMPT_MODE_CUSTOM,
            "extra_prompt": " Sei knapp. ",
            "max_chars": 150.0,
            "window_hours": 10.0,
            "interval": "240",
            "start_time": "06:00:00",
        },
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    await hass.async_block_till_done()

    buero = next(s for s in mock_entry.subentries.values() if s.title == "Büro")
    assert buero.data == {
        "name": "Büro",
        "persons": ["person.joachim", "person.linda"],
        "addressed": ["person.joachim"],
        "person_entities": {
            "person.joachim": ["calendar.joachim", "sensor.handy_akku"],
            "person.linda": ["calendar.linda"],
        },
        "shared_entities": ["calendar.birthdays", "weather.home"],
        "calendar_lookahead": {"calendar.joachim": 1, "calendar.birthdays": 168},
        "extra_prompt_mode": PROMPT_MODE_CUSTOM,
        "extra_prompt": "Sei knapp.",
        "max_chars": 150,
        "window_hours": 10,
        "interval": "240",
        "start_time": "06:00:00",
    }
    assert hass.states.get("sensor.ai_briefing_buro") is not None
    assert hass.states.get("button.ai_briefing_buro_generate") is not None


async def test_briefing_without_persons_or_calendars(
    hass: HomeAssistant, mock_entry: MockConfigEntry, backends: FakeBackends
) -> None:
    mock_entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(mock_entry.entry_id)
    await hass.async_block_till_done()

    result = await hass.config_entries.subentries.async_init(
        (mock_entry.entry_id, SUBENTRY_BRIEFING),
        context={"source": config_entries.SOURCE_USER},
    )
    result = await hass.config_entries.subentries.async_configure(
        result["flow_id"], {"name": "Flur"}
    )
    assert result["step_id"] == "entities"
    assert set(result["data_schema"].schema) == {"shared_entities"}
    result = await hass.config_entries.subentries.async_configure(
        result["flow_id"], {"shared_entities": ["weather.home"]}
    )
    assert result["step_id"] == "text"


async def test_reconfigure_briefing(
    hass: HomeAssistant, mock_entry: MockConfigEntry, backends: FakeBackends
) -> None:
    mock_entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(mock_entry.entry_id)
    await hass.async_block_till_done()

    joachim = next(s for s in mock_entry.subentries.values() if s.title == "Joachim")
    result = await mock_entry.start_subentry_reconfigure_flow(hass, joachim.subentry_id)
    assert result["step_id"] == "basics"
    result = await hass.config_entries.subentries.async_configure(
        result["flow_id"],
        {"name": "Joachim", "persons": ["person.joachim", "person.linda"]},
    )
    assert result["step_id"] == "addressing"
    result = await hass.config_entries.subentries.async_configure(
        result["flow_id"], {"addressed": ["person.joachim"]}
    )
    result = await hass.config_entries.subentries.async_configure(
        result["flow_id"],
        {"Joachim": ["calendar.joachim"], "Linda": ["calendar.linda"]},
    )
    assert result["step_id"] == "lookahead"
    result = await hass.config_entries.subentries.async_configure(result["flow_id"], {})
    result = await hass.config_entries.subentries.async_configure(
        result["flow_id"],
        {
            "extra_prompt_mode": PROMPT_MODE_NONE,
            "max_chars": 120,
            "window_hours": 12,
            "interval": "1440",
            "start_time": "05:30:00",
        },
    )
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "reconfigure_successful"
    await hass.async_block_till_done()
    sub = mock_entry.subentries[joachim.subentry_id]
    assert sub.data["max_chars"] == 120
    assert sub.data["interval"] == "1440"
    assert sub.data["extra_prompt_mode"] == PROMPT_MODE_NONE
    assert sub.data["extra_prompt"] == ""
    assert sub.data["shared_entities"] == []
    assert mock_entry.runtime_data.extra_prompt(sub) == ""

    # Switching a reconfigured briefing back to the integration default prompt
    result = await mock_entry.start_subentry_reconfigure_flow(hass, joachim.subentry_id)
    result = await hass.config_entries.subentries.async_configure(
        result["flow_id"],
        {"name": "Joachim", "persons": ["person.joachim", "person.linda"]},
    )
    result = await hass.config_entries.subentries.async_configure(
        result["flow_id"], {"addressed": ["person.joachim"]}
    )
    result = await hass.config_entries.subentries.async_configure(
        result["flow_id"],
        {"Joachim": ["calendar.joachim"], "Linda": ["calendar.linda"]},
    )
    result = await hass.config_entries.subentries.async_configure(result["flow_id"], {})
    result = await hass.config_entries.subentries.async_configure(
        result["flow_id"],
        {
            "extra_prompt_mode": PROMPT_MODE_DEFAULT,
            "max_chars": 300,
            "window_hours": 12,
            "interval": "1440",
            "start_time": "05:30:00",
        },
    )
    assert result["type"] is FlowResultType.ABORT
    await hass.async_block_till_done()
    sub = mock_entry.subentries[joachim.subentry_id]
    assert sub.data["extra_prompt_mode"] == PROMPT_MODE_DEFAULT
    assert mock_entry.runtime_data.extra_prompt(sub) == DEFAULT_EXTRA_PROMPT_EN

    # removing a briefing removes its entities and its device
    assert hass.config_entries.async_remove_subentry(mock_entry, joachim.subentry_id)
    await hass.async_block_till_done()
    assert hass.states.get("sensor.ai_briefing_joachim") is None
    devices = dr.async_entries_for_config_entry(dr.async_get(hass), mock_entry.entry_id)
    assert all((DOMAIN, joachim.subentry_id) not in d.identifiers for d in devices)
    assert len(devices) == 1


async def test_entry_forms_suggest_values(
    hass: HomeAssistant, mock_entry: MockConfigEntry, backends: FakeBackends
) -> None:
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )
    # Empty values are not suggested, the prompt falls back to the default text
    assert suggested_values(result) == {"global_prompt": DEFAULT_GLOBAL_PROMPT_EN}

    mock_entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(mock_entry.entry_id)
    await hass.async_block_till_done()
    result = await hass.config_entries.options.async_init(mock_entry.entry_id)
    assert suggested_values(result) == {
        "ai_task_entity": "ai_task.test",
        "global_prompt": DEFAULT_GLOBAL_PROMPT_EN,
    }


async def test_reconfigure_suggests_saved_values(
    hass: HomeAssistant, mock_entry: MockConfigEntry, backends: FakeBackends
) -> None:
    mock_entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(mock_entry.entry_id)
    await hass.async_block_till_done()
    joachim = next(s for s in mock_entry.subentries.values() if s.title == "Joachim")
    hass.config_entries.async_update_subentry(
        mock_entry,
        joachim,
        data={**joachim.data, "calendar_lookahead": {"calendar.linda": 30}},
    )
    await hass.async_block_till_done()

    result = await mock_entry.start_subentry_reconfigure_flow(hass, joachim.subentry_id)
    assert result["step_id"] == "basics"
    assert suggested_values(result) == {"persons": ["person.linda", "person.joachim"]}
    result = await hass.config_entries.subentries.async_configure(
        result["flow_id"],
        {"name": "Joachim", "persons": ["person.linda", "person.joachim"]},
    )
    result = await hass.config_entries.subentries.async_configure(
        result["flow_id"], {"addressed": ["person.joachim"]}
    )
    assert result["step_id"] == "entities"
    assert suggested_values(result) == {
        "Linda": ["calendar.linda"],
        "Joachim": ["calendar.joachim", "sensor.handy_akku"],
        "shared_entities": ["calendar.family", "weather.home", "todo.einkauf"],
    }
    result = await hass.config_entries.subentries.async_configure(
        result["flow_id"],
        {
            "Linda": ["calendar.linda"],
            "Joachim": ["calendar.joachim"],
            "shared_entities": ["calendar.family"],
        },
    )
    assert result["step_id"] == "lookahead"
    assert set(result["data_schema"].schema) == {
        "Kalender Linda",
        "Kalender Joachim",
        "Familie",
    }
    assert suggested_values(result) == {
        "Kalender Linda": {"days": 1, "hours": 6, "minutes": 0}
    }
    result = await hass.config_entries.subentries.async_configure(result["flow_id"], {})
    assert result["step_id"] == "text"
    assert suggested_values(result) == {"extra_prompt": "Sei knapp."}
