"""Diagnostics download for AI Briefing.

Free text that may be personal (appointment titles, locations, names of the
addressed people, prompts and generated texts) is redacted. Entity ids,
structure, results, timings and errors stay visible for troubleshooting.
"""

from __future__ import annotations

from typing import Any

from homeassistant.components.diagnostics import async_redact_data
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceEntry

from . import BriefingConfigEntry
from .const import DOMAIN

TO_REDACT = {
    "addressed",
    "also",
    "data_block",
    "extra_prompt",
    "global_prompt",
    "location",
    "markdown",
    "others",
    "plain_text",
    "prompt",
    "raw_response",
    "shortened_response",
    "summary",
    "text",
}


def _briefing(entry: BriefingConfigEntry, subentry_id: str) -> dict[str, Any]:
    manager = entry.runtime_data
    subentry = manager.briefings[subentry_id]
    return {
        "config": dict(subentry.data),
        "state": manager.states[subentry_id].as_dict(),
    }


def _main(entry: BriefingConfigEntry) -> dict[str, Any]:
    manager = entry.runtime_data
    return {
        "version": manager.version,
        "ai_task_entity": manager.ai_task_entity,
        "ai_task_entity_used": manager.ai_task_entity_used,
        "global_prompt": manager.global_prompt,
        "language": manager.language,
    }


async def async_get_config_entry_diagnostics(
    hass: HomeAssistant, entry: BriefingConfigEntry
) -> dict[str, Any]:
    """Diagnostics of the whole integration."""
    data = {
        **_main(entry),
        "briefings": {
            sid: _briefing(entry, sid) for sid in entry.runtime_data.briefings
        },
    }
    return async_redact_data(data, TO_REDACT)


async def async_get_device_diagnostics(
    hass: HomeAssistant, entry: BriefingConfigEntry, device: DeviceEntry
) -> dict[str, Any]:
    """Diagnostics of one briefing device."""
    subentry_id = next(
        ident for domain, ident in device.identifiers if domain == DOMAIN
    )
    data = {**_main(entry), "briefing": _briefing(entry, subentry_id)}
    return async_redact_data(data, TO_REDACT)
