"""LLM access via an AI Task entity."""

from __future__ import annotations

import asyncio
from dataclasses import dataclass
from typing import Any

from homeassistant.core import HomeAssistant, ServiceResponse
from homeassistant.exceptions import HomeAssistantError

from .const import AI_TASK_TIMEOUT, DOMAIN

# Stored by the ai_task integration. Read without importing it: its package
# pulls in conversation and its requirements, which may not be installed.
AI_TASK_PREFERENCES = "ai_task_preferences"


@dataclass(slots=True)
class LLMResult:
    """Result of an LLM call."""

    text: str
    token_usage: dict[str, Any] | None = None


class BriefingLLMError(HomeAssistantError):
    """Raised when no briefing could be produced; the message is translatable."""

    def __init__(self, translation_key: str, **placeholders: str) -> None:
        """Initialise with a key of the "exceptions" translations."""
        super().__init__(
            translation_domain=DOMAIN,
            translation_key=translation_key,
            translation_placeholders=placeholders,
        )


def default_ai_task_entity(hass: HomeAssistant) -> str | None:
    """AI Task entity Home Assistant uses for data generation by default."""
    preferences = hass.data.get(AI_TASK_PREFERENCES)
    entity_id = getattr(preferences, "gen_data_entity_id", None)
    return entity_id if isinstance(entity_id, str) else None


def _extract_usage(response: ServiceResponse) -> dict[str, Any] | None:
    """Best effort: some integrations expose token usage in their response."""
    if not response:
        return None
    for container in (response, response.get("data")):
        if not isinstance(container, dict):
            continue
        for key in ("usage", "token_usage"):
            if isinstance(usage := container.get(key), dict):
                return usage
    return None


async def async_generate_text(
    hass: HomeAssistant,
    *,
    entity_id: str,
    instructions: str,
    task_name: str,
) -> LLMResult:
    """Ask the AI Task entity for a text answer."""
    try:
        async with asyncio.timeout(AI_TASK_TIMEOUT):
            response = await hass.services.async_call(
                "ai_task",
                "generate_data",
                {
                    "task_name": task_name,
                    "entity_id": entity_id,
                    "instructions": instructions,
                },
                blocking=True,
                return_response=True,
            )
    except TimeoutError as err:
        raise BriefingLLMError("ai_task_timeout", timeout=str(AI_TASK_TIMEOUT)) from err
    except HomeAssistantError as err:
        raise BriefingLLMError("ai_task_failed", error=str(err)) from err
    data = (response or {}).get("data")
    if not isinstance(data, str):
        data = "" if data is None else str(data)
    return LLMResult(text=data, token_usage=_extract_usage(response))
