"""Diagnostics download for AI Briefing.

Because a personal briefing brings together names, appointments, locations,
open tasks and entity states, diagnostics redact personal content strictly:
display names, person lists, calendar and to-do texts, free-text states and
string attributes of generic entities, custom prompts, the data block and
generated texts are replaced with **REDACTED**. Entity IDs, technical
structure, numeric values, standard Home Assistant states, prompt modes,
results, timings and errors stay visible for troubleshooting.
"""

from __future__ import annotations

from typing import Any

from homeassistant.components.diagnostics import REDACTED, async_redact_data
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceEntry

from . import BriefingConfigEntry
from .const import CONF_GLOBAL_PROMPT, DOMAIN, PROMPT_MODE_CUSTOM, PROMPT_MODE_DEFAULT

CONFIG_TO_REDACT = frozenset({"extra_prompt", "name"})

STATE_TO_REDACT = frozenset(
    {
        "addressed",
        "also",
        "data_block",
        "location",
        "markdown",
        "name",
        "others",
        "plain_text",
        "prompt",
        "raw_response",
        "shortened_response",
        "summary",
        "text",
    }
)

_STRUCTURED_DOMAINS = frozenset({"calendar", "todo", "weather"})

# Standard non-personal Home Assistant entity states; custom zone names,
# geocoded addresses and other free-text states are redacted.
_SAFE_GENERIC_STATES = frozenset(
    {
        "above_horizon",
        "active",
        "armed_away",
        "armed_custom_bypass",
        "armed_home",
        "armed_night",
        "armed_vacation",
        "arming",
        "auto",
        "below_horizon",
        "buffering",
        "charging",
        "cleaning",
        "closed",
        "closing",
        "cool",
        "disarmed",
        "disarming",
        "discharging",
        "docked",
        "dry",
        "error",
        "fan_only",
        "full",
        "heat",
        "heat_cool",
        "home",
        "idle",
        "inactive",
        "jammed",
        "locked",
        "locking",
        "mowing",
        "none",
        "not_charging",
        "not_home",
        "off",
        "ok",
        "on",
        "open",
        "opening",
        "paused",
        "pending",
        "playing",
        "problem",
        "returning",
        "standby",
        "stopped",
        "triggered",
        "unavailable",
        "unknown",
        "unlocked",
        "unlocking",
    }
)


def _redact_attribute(key: str, val: Any) -> Any:
    if isinstance(val, str) and val and key != "device_class":
        return REDACTED
    return val


def _redact_generic_item(item: dict[str, Any]) -> None:
    state = item.get("state")
    if isinstance(state, str) and state and state not in _SAFE_GENERIC_STATES:
        item["state"] = REDACTED
    if isinstance(attributes := item.get("attributes"), dict):
        item["attributes"] = {
            key: _redact_attribute(key, val) for key, val in attributes.items()
        }


def _briefing(entry: BriefingConfigEntry, subentry_id: str) -> dict[str, Any]:
    manager = entry.runtime_data
    subentry = manager.briefings[subentry_id]
    state = manager.states[subentry_id].as_dict()
    for group in state["raw_payload"].get("groups", []):
        for item in group.get("items", []):
            if item.get("domain") not in _STRUCTURED_DOMAINS:
                _redact_generic_item(item)
    return {
        "config": async_redact_data(dict(subentry.data), CONFIG_TO_REDACT),
        "state": async_redact_data(state, STATE_TO_REDACT),
    }


def _main(entry: BriefingConfigEntry) -> dict[str, Any]:
    manager = entry.runtime_data
    custom_prompt = str(entry.options.get(CONF_GLOBAL_PROMPT) or "").strip()
    mode = PROMPT_MODE_CUSTOM if custom_prompt else PROMPT_MODE_DEFAULT
    return {
        "version": manager.version,
        "ai_task_entity": manager.ai_task_entity,
        "ai_task_entity_used": manager.ai_task_entity_used,
        "global_prompt_mode": mode,
        "global_prompt": REDACTED if custom_prompt else "",
        "language": manager.language,
    }


async def async_get_config_entry_diagnostics(
    hass: HomeAssistant, entry: BriefingConfigEntry
) -> dict[str, Any]:
    """Diagnostics of the whole integration."""
    return {
        **_main(entry),
        "briefings": {
            sid: _briefing(entry, sid) for sid in entry.runtime_data.briefings
        },
    }


async def async_get_device_diagnostics(
    hass: HomeAssistant, entry: BriefingConfigEntry, device: DeviceEntry
) -> dict[str, Any]:
    """Diagnostics of one briefing device.

    Orphaned devices without a matching briefing only report the main data.
    """
    subentry_id = next(
        (ident for domain, ident in device.identifiers if domain == DOMAIN), None
    )
    if subentry_id is None or subentry_id not in entry.runtime_data.briefings:
        return {**_main(entry), "briefing": None}
    return {**_main(entry), "briefing": _briefing(entry, subentry_id)}
