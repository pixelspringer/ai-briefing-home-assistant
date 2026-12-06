"""Sensors: the briefing text plus two diagnostic sensors."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from homeassistant.components.sensor import SensorDeviceClass, SensorEntity
from homeassistant.config_entries import ConfigSubentry
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.helpers.restore_state import RestoreEntity
from homeassistant.util import dt as dt_util

from . import BriefingConfigEntry
from .const import (
    ATTR_ADDRESSED,
    ATTR_CHAR_COUNT,
    ATTR_DATA_BLOCK,
    ATTR_DATA_HASH,
    ATTR_DURATION,
    ATTR_GENERATED_AT,
    ATTR_LAST_ERROR,
    ATTR_MARKDOWN,
    ATTR_PLAIN_TEXT,
    ATTR_PROMPT,
    ATTR_RAW_PAYLOAD,
    ATTR_RAW_RESPONSE,
    ATTR_RESULT,
    ATTR_SHORTENED_RESPONSE,
    ATTR_TOKEN_USAGE,
    ATTR_TRUNCATED,
    STATE_PREVIEW_LENGTH,
)
from .entity import BriefingEntity
from .manager import BriefingManager
from .prompt import to_plain_text

PARALLEL_UPDATES = 0


async def async_setup_entry(
    hass: HomeAssistant,
    entry: BriefingConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the sensors of every briefing."""
    manager = entry.runtime_data
    for subentry_id, subentry in manager.briefings.items():
        async_add_entities(
            [
                BriefingTextSensor(manager, subentry),
                BriefingLastRunSensor(manager, subentry),
                BriefingPromptSensor(manager, subentry),
            ],
            config_subentry_id=subentry_id,
        )


def _iso(value: datetime | None) -> str | None:
    return value.isoformat() if value else None


class BriefingTextSensor(BriefingEntity, SensorEntity, RestoreEntity):
    """The briefing: first 250 characters as state, full text as attribute."""

    _attr_name = None
    _attr_translation_key = "briefing"
    _unrecorded_attributes = frozenset({ATTR_MARKDOWN, ATTR_PLAIN_TEXT, ATTR_DATA_HASH})

    def __init__(self, manager: BriefingManager, subentry: ConfigSubentry) -> None:
        """Initialise."""
        super().__init__(manager, subentry, "briefing")

    @property
    def native_value(self) -> str | None:
        """Short preview of the briefing; the full text is in `markdown`."""
        text = self.briefing.text
        if not text:
            return None
        if len(text) <= STATE_PREVIEW_LENGTH:
            return text
        return text[: STATE_PREVIEW_LENGTH - 1].rstrip() + "…"

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Return details."""
        state = self.briefing
        text = state.text or ""
        return {
            ATTR_MARKDOWN: text,
            ATTR_PLAIN_TEXT: to_plain_text(text),
            ATTR_GENERATED_AT: _iso(state.generated_at),
            ATTR_CHAR_COUNT: len(text),
            ATTR_TRUNCATED: state.truncated,
            ATTR_ADDRESSED: state.addressed,
            ATTR_TOKEN_USAGE: state.token_usage,
            ATTR_LAST_ERROR: state.last_error,
            ATTR_DATA_HASH: state.data_hash,
        }

    async def async_added_to_hass(self) -> None:
        """Restore the previous briefing instead of calling the AI on startup."""
        await super().async_added_to_hass()
        last = await self.async_get_last_state()
        if last is None or last.state in ("unknown", "unavailable", ""):
            return
        attrs = last.attributes
        generated_at = attrs.get(ATTR_GENERATED_AT)
        self.manager.async_restore(
            self._subentry_id,
            text=attrs.get(ATTR_MARKDOWN) or last.state,
            generated_at=dt_util.parse_datetime(generated_at)
            if isinstance(generated_at, str)
            else None,
            truncated=bool(attrs.get(ATTR_TRUNCATED)),
            addressed=list(attrs.get(ATTR_ADDRESSED) or []),
            token_usage=attrs.get(ATTR_TOKEN_USAGE),
            data_hash=attrs.get(ATTR_DATA_HASH),
        )


class BriefingLastRunSensor(BriefingEntity, SensorEntity, RestoreEntity):
    """Diagnostics: when the last run happened and what it did."""

    _attr_translation_key = "last_run"
    _attr_entity_category = EntityCategory.DIAGNOSTIC
    _attr_device_class = SensorDeviceClass.TIMESTAMP

    def __init__(self, manager: BriefingManager, subentry: ConfigSubentry) -> None:
        """Initialise."""
        super().__init__(manager, subentry, "last_run")

    @property
    def native_value(self) -> datetime | None:
        """Time of the last run."""
        return self.briefing.last_run_at

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Result, duration, tokens and error of the last run."""
        state = self.briefing
        return {
            ATTR_RESULT: state.result,
            ATTR_DURATION: state.duration_seconds,
            ATTR_TOKEN_USAGE: state.token_usage,
            ATTR_LAST_ERROR: state.last_error,
        }

    async def async_added_to_hass(self) -> None:
        """Restore time, result and duration of the last run after a restart.

        Token usage and the last error belong to the briefing text and are
        not restored here.
        """
        await super().async_added_to_hass()
        last = await self.async_get_last_state()
        if last is None or last.state in ("unknown", "unavailable", ""):
            return
        last_run_at = dt_util.parse_datetime(last.state)
        if last_run_at is None or last_run_at.tzinfo is None:
            return
        result = last.attributes.get(ATTR_RESULT)
        duration = last.attributes.get(ATTR_DURATION)
        self.manager.async_restore(
            self._subentry_id,
            last_run_at=last_run_at,
            result=result if isinstance(result, str) else None,
            duration_seconds=float(duration)
            if isinstance(duration, int | float) and not isinstance(duration, bool)
            else None,
        )


class BriefingPromptSensor(BriefingEntity, SensorEntity):
    """Diagnostics: data block and prompt as sent to the AI."""

    _attr_translation_key = "prompt"
    _attr_entity_category = EntityCategory.DIAGNOSTIC
    _attr_entity_registry_enabled_default = False
    _unrecorded_attributes = frozenset(
        {
            ATTR_DATA_BLOCK,
            ATTR_PROMPT,
            ATTR_RAW_RESPONSE,
            ATTR_SHORTENED_RESPONSE,
            ATTR_RAW_PAYLOAD,
        }
    )

    def __init__(self, manager: BriefingManager, subentry: ConfigSubentry) -> None:
        """Initialise."""
        super().__init__(manager, subentry, "prompt")

    @property
    def native_value(self) -> int | None:
        """Number of characters of the prompt."""
        prompt = self.briefing.prompt
        return len(prompt) if prompt is not None else None

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Data block, prompt, raw answers and raw payload."""
        state = self.briefing
        return {
            ATTR_DATA_BLOCK: state.data_block,
            ATTR_PROMPT: state.prompt,
            ATTR_RAW_RESPONSE: state.raw_response,
            ATTR_SHORTENED_RESPONSE: state.shortened_response,
            ATTR_RAW_PAYLOAD: state.raw_payload,
        }
