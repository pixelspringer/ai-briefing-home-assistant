"""Briefing manager: collection, prompting, LLM calls and scheduling."""

from __future__ import annotations

import asyncio
from dataclasses import asdict, dataclass, field
from datetime import datetime, time
import logging
from time import monotonic
from typing import Any

from homeassistant.config_entries import ConfigEntry, ConfigSubentry
from homeassistant.const import STATE_UNAVAILABLE
from homeassistant.core import CALLBACK_TYPE, HomeAssistant, callback
from homeassistant.helpers import issue_registry as ir
from homeassistant.helpers.dispatcher import async_dispatcher_send
from homeassistant.helpers.event import async_track_time_change
from homeassistant.util import dt as dt_util

from .collector import collect_payload
from .const import (
    CONF_ADDRESSED,
    CONF_AI_TASK_ENTITY,
    CONF_CALENDAR_LOOKAHEAD,
    CONF_EXTRA_PROMPT,
    CONF_EXTRA_PROMPT_MODE,
    CONF_GLOBAL_PROMPT,
    CONF_INTERVAL,
    CONF_MAX_CHARS,
    CONF_NAME,
    CONF_PERSON_ENTITIES,
    CONF_PERSONS,
    CONF_SHARED_ENTITIES,
    CONF_START_TIME,
    CONF_WINDOW_HOURS,
    DEFAULT_EXTRA_PROMPT_DE,
    DEFAULT_EXTRA_PROMPT_EN,
    DEFAULT_GLOBAL_PROMPT_DE,
    DEFAULT_GLOBAL_PROMPT_EN,
    DEFAULT_INTERVAL,
    DEFAULT_MAX_CHARS,
    DEFAULT_START_TIME,
    DEFAULT_WINDOW_HOURS,
    DOMAIN,
    ISSUE_AI_TASK_NOT_SET,
    ISSUE_AI_TASK_UNAVAILABLE,
    MAX_MAX_CHARS,
    PROMPT_MODE_CUSTOM,
    PROMPT_MODE_NONE,
    RESULT_ERROR,
    RESULT_GENERATED,
    RESULT_PREVIEW,
    RESULT_SKIPPED,
    SIGNAL_UPDATED,
    SUBENTRY_BRIEFING,
)
from .llm import BriefingLLMError, async_generate_text, default_ai_task_entity
from .prompt import (
    build_instructions,
    build_shorten_instruction,
    clean_output,
    data_hash,
    enforce_length,
    is_german,
    join_rules,
    render_data_block,
)

_LOGGER = logging.getLogger(__name__)

_AI_TASK_ISSUES = (ISSUE_AI_TASK_UNAVAILABLE, ISSUE_AI_TASK_NOT_SET)


@dataclass(slots=True)
class BriefingState:
    """Latest text and diagnostics of one briefing."""

    subentry_id: str
    name: str
    # The briefing
    text: str | None = None
    generated_at: datetime | None = None
    truncated: bool = False
    token_usage: dict[str, Any] | None = None
    last_error: str | None = None
    addressed: list[str] = field(default_factory=list)
    data_hash: str | None = None
    # Diagnostics of the last run
    last_run_at: datetime | None = None
    result: str | None = None
    duration_seconds: float | None = None
    data_block: str | None = None
    prompt: str | None = None
    raw_response: str | None = None
    shortened_response: str | None = None
    raw_payload: dict[str, Any] = field(default_factory=dict)

    def as_dict(self) -> dict[str, Any]:
        """Serialisable dict (service response, diagnostics)."""
        data = asdict(self)
        for key in ("generated_at", "last_run_at"):
            if data[key] is not None:
                data[key] = data[key].isoformat()
        return data


def _is_number(value: Any) -> bool:
    """Return whether the value is an int or float, but not a bool."""
    return isinstance(value, int | float) and not isinstance(value, bool)


def _sum_usage(
    first: dict[str, Any] | None, second: dict[str, Any] | None
) -> dict[str, Any] | None:
    """Add up the token usage of two LLM calls.

    Numbers are summed key by key, nested dicts recursively. Other values
    keep the first call's value; keys only the second call has are added.

    Args:
        first: Usage of the first call, if the provider reported any.
        second: Usage of the second call, if the provider reported any.

    Returns:
        The combined usage, or the other one if one of them is None.
    """
    if first is None or second is None:
        return first if second is None else second
    total = dict(first)
    for key, value in second.items():
        current = total.get(key)
        if _is_number(current) and _is_number(value):
            total[key] = current + value
        elif isinstance(current, dict) and isinstance(value, dict):
            total[key] = _sum_usage(current, value)
        else:
            total.setdefault(key, value)
    return total


def schedule_times(interval: str, start: str) -> tuple[list[int], list[int]]:
    """Hours and minutes of all runs: start time plus multiples of the interval.

    Every interval divides 24 h, so the product of hours and minutes is
    exactly the set of run times (e.g. 30 min: every hour at :mm and :mm+30).
    """
    step = int(interval)
    begin = time.fromisoformat(start)
    first = begin.hour * 60 + begin.minute
    runs = sorted({(first + n * step) % 1440 for n in range(1440 // step)})
    return sorted({r // 60 for r in runs}), sorted({r % 60 for r in runs})


class BriefingManager:
    """Runtime object stored on the config entry."""

    def __init__(
        self, hass: HomeAssistant, entry: ConfigEntry, version: str | None = None
    ) -> None:
        """Initialise the manager."""
        self.hass = hass
        self.entry = entry
        self.version = version
        self.states: dict[str, BriefingState] = {
            sid: BriefingState(sid, sub.data.get(CONF_NAME) or sub.title)
            for sid, sub in self.briefings.items()
        }
        self._locks: dict[str, asyncio.Lock] = {}
        self._unsub: list[CALLBACK_TYPE] = []
        # Reason of the current AI Task problem, so it is reported only once
        self._ai_task_problem: str | None = None

    # ------------------------------------------------------------------ config
    @property
    def language(self) -> str:
        """Language used for the data block."""
        return self.hass.config.language or "en"

    @property
    def ai_task_entity(self) -> str | None:
        """AI Task entity chosen in the options; None means the HA default."""
        return self.entry.options.get(CONF_AI_TASK_ENTITY) or None

    @property
    def ai_task_entity_used(self) -> str | None:
        """AI Task entity that writes the briefings."""
        return self.ai_task_entity or default_ai_task_entity(self.hass)

    @property
    def global_prompt(self) -> str:
        """Global prompt, falling back to the default text when empty."""
        prompt = str(self.entry.options.get(CONF_GLOBAL_PROMPT) or "").strip()
        if prompt:
            return prompt
        if is_german(self.language):
            return DEFAULT_GLOBAL_PROMPT_DE
        return DEFAULT_GLOBAL_PROMPT_EN

    def extra_prompt(self, sub: ConfigSubentry) -> str:
        """Device prompt of a briefing: default, custom or none."""
        data = sub.data
        custom = str(data.get(CONF_EXTRA_PROMPT) or "").strip()
        mode = data.get(CONF_EXTRA_PROMPT_MODE)
        if mode == PROMPT_MODE_NONE:
            return ""
        if mode == PROMPT_MODE_CUSTOM or (mode is None and custom):
            return custom
        if is_german(self.language):
            return DEFAULT_EXTRA_PROMPT_DE
        return DEFAULT_EXTRA_PROMPT_EN

    @property
    def briefings(self) -> dict[str, ConfigSubentry]:
        """All briefing subentries keyed by subentry id."""
        return {
            sid: sub
            for sid, sub in self.entry.subentries.items()
            if sub.subentry_type == SUBENTRY_BRIEFING
        }

    # --------------------------------------------------------------- schedule
    @callback
    def async_start(self) -> None:
        """Register the interval schedule of every briefing."""
        for sid, sub in self.briefings.items():
            hours, minutes = schedule_times(
                sub.data.get(CONF_INTERVAL, DEFAULT_INTERVAL),
                sub.data.get(CONF_START_TIME, DEFAULT_START_TIME),
            )

            @callback
            def _run(_now: datetime, subentry_id: str = sid) -> None:
                # Tied to the entry, so unloading cancels a running generation
                self.entry.async_create_background_task(
                    self.hass,
                    self.async_generate(subentry_id, force=False, raise_on_error=False),
                    f"{DOMAIN} scheduled run {subentry_id}",
                )

            self._unsub.append(
                async_track_time_change(
                    self.hass, _run, hour=hours, minute=minutes, second=0
                )
            )

    @callback
    def async_stop(self) -> None:
        """Remove the schedules and the repair issues."""
        while self._unsub:
            self._unsub.pop()()
        self._delete_ai_task_issues()

    # -------------------------------------------------------------- generate
    async def _async_collect(
        self, sub: ConfigSubentry, now: datetime
    ) -> tuple[dict[str, Any], str, str]:
        """Payload, data block and full prompt of a briefing."""
        data = sub.data
        payload = await collect_payload(
            self.hass,
            persons=list(data.get(CONF_PERSONS) or []),
            addressed=list(data.get(CONF_ADDRESSED) or []),
            person_entities=dict(data.get(CONF_PERSON_ENTITIES) or {}),
            shared_entities=list(data.get(CONF_SHARED_ENTITIES) or []),
            lookahead=dict(data.get(CONF_CALENDAR_LOOKAHEAD) or {}),
            window_hours=int(data.get(CONF_WINDOW_HOURS, DEFAULT_WINDOW_HOURS)),
            max_chars=self._max_chars(sub),
            now=now,
            language=self.language,
        )
        block = render_data_block(payload, self.language)
        prompt = build_instructions(
            block,
            global_prompt=self.global_prompt,
            extra_prompt=self.extra_prompt(sub),
            language=self.language,
        )
        return payload, block, prompt

    @staticmethod
    def _max_chars(sub: ConfigSubentry) -> int:
        return min(int(sub.data.get(CONF_MAX_CHARS, DEFAULT_MAX_CHARS)), MAX_MAX_CHARS)

    def _lock(self, subentry_id: str) -> asyncio.Lock:
        return self._locks.setdefault(subentry_id, asyncio.Lock())

    async def async_preview(self, subentry_id: str) -> BriefingState:
        """Build data block and prompt without calling the AI."""
        sub = self.briefings[subentry_id]
        state = self.states[subentry_id]
        async with self._lock(subentry_id):
            started = monotonic()
            now = dt_util.now().replace(microsecond=0)
            payload, block, prompt = await self._async_collect(sub, now)
            state.raw_payload, state.data_block, state.prompt = payload, block, prompt
            state.raw_response = state.shortened_response = None
            self._finish_run(state, now, RESULT_PREVIEW, started)
        return state

    async def async_generate(
        self, subentry_id: str, *, force: bool = True, raise_on_error: bool = True
    ) -> BriefingState:
        """Generate a briefing; without force, skip it when nothing changed."""
        sub = self.briefings[subentry_id]
        async with self._lock(subentry_id):
            return await self._async_generate_locked(sub, force, raise_on_error)

    async def _async_generate_locked(
        self, sub: ConfigSubentry, force: bool, raise_on_error: bool
    ) -> BriefingState:
        state = self.states[sub.subentry_id]
        started = monotonic()
        now = dt_util.now().replace(microsecond=0)
        try:
            result = await self._async_run(sub, state, now, force=force)
        except BriefingLLMError as err:
            # A missing AI Task entity is reported once by _check_ai_task
            if (
                err.translation_key not in _AI_TASK_ISSUES
                and str(err) != state.last_error
            ):
                _LOGGER.warning("Briefing '%s' failed: %s", state.name, err)
            self._record_error(state, now, started, err)
            if raise_on_error:
                raise
        except Exception as err:
            error = BriefingLLMError(
                "unexpected_error", error=f"{type(err).__name__}: {err}"
            )
            if str(error) != state.last_error:
                _LOGGER.exception("Unexpected error in briefing '%s'", state.name)
            self._record_error(state, now, started, error)
            if raise_on_error:
                raise error from err
        else:
            self._finish_run(state, now, result, started)
        return state

    async def _async_run(
        self, sub: ConfigSubentry, state: BriefingState, now: datetime, *, force: bool
    ) -> str:
        """Collect, ask the AI and store the text; returns the run result."""
        entity_id = self._check_ai_task()
        max_chars = self._max_chars(sub)
        payload, block, prompt = await self._async_collect(sub, now)
        state.raw_payload, state.data_block, state.prompt = payload, block, prompt
        fingerprint = data_hash(
            payload,
            self.language,
            rules=join_rules(self.global_prompt, self.extra_prompt(sub)),
            entity_id=entity_id,
        )
        if (
            not force
            and state.text
            and state.last_error is None
            and state.data_hash == fingerprint
        ):
            _LOGGER.debug(
                "Briefing '%s' unchanged (hash=%s), skipping", state.name, fingerprint
            )
            return RESULT_SKIPPED

        _LOGGER.debug(
            "Generating briefing '%s' via %s (prompt=%s chars, max_chars=%s, hash=%s)",
            state.name,
            entity_id,
            len(prompt),
            max_chars,
            fingerprint,
        )
        task_name = f"AI Briefing {state.name}"
        llm = await async_generate_text(
            self.hass, entity_id=entity_id, instructions=prompt, task_name=task_name
        )
        state.raw_response = llm.text
        state.shortened_response = None
        token_usage = llm.token_usage
        text = clean_output(llm.text)
        if not text:
            raise BriefingLLMError("empty_answer")
        if len(text) > max_chars:
            _LOGGER.debug(
                "Briefing too long (%s > %s), asking to shorten", len(text), max_chars
            )
            try:
                retry = await async_generate_text(
                    self.hass,
                    entity_id=entity_id,
                    instructions=build_shorten_instruction(
                        prompt, text, max_chars, self.language
                    ),
                    task_name=f"{task_name} (shorten)",
                )
            except BriefingLLMError as err:
                _LOGGER.debug("Shorten retry failed: %s", err)
            else:
                state.shortened_response = retry.text
                # The retry is billed even when its answer is not used
                token_usage = _sum_usage(token_usage, retry.token_usage)
                if (shorter := clean_output(retry.text)) and len(shorter) < len(text):
                    text = shorter
        text, truncated = enforce_length(text, max_chars)
        _LOGGER.debug(
            "Briefing '%s' generated (%s chars, truncated=%s)",
            state.name,
            len(text),
            truncated,
        )

        state.text = text
        state.generated_at = now
        state.truncated = truncated
        state.token_usage = token_usage
        state.last_error = None
        state.addressed = list(payload["addressed"])
        state.data_hash = fingerprint
        return RESULT_GENERATED

    def _check_ai_task(self) -> str:
        """Return the AI Task entity; warn once and raise a repair while missing."""
        entity_id = self.ai_task_entity_used
        current = self.hass.states.get(entity_id) if entity_id else None
        if entity_id and current is not None and current.state != STATE_UNAVAILABLE:
            if self._ai_task_problem is not None:
                self._ai_task_problem = None
                _LOGGER.info("AI Task entity %s recovered", entity_id)
                self._delete_ai_task_issues()
            return entity_id
        if entity_id:
            issue_id = ISSUE_AI_TASK_UNAVAILABLE
            placeholders = {"entity_id": entity_id}
            reason = f"AI Task entity {entity_id} is not available"
        else:
            issue_id = ISSUE_AI_TASK_NOT_SET
            placeholders = {}
            reason = "No AI Task entity is selected and there is no default"
        if self._ai_task_problem != reason:
            self._ai_task_problem = reason
            _LOGGER.warning("%s, briefings are not generated", reason)
            self._delete_ai_task_issues(keep=issue_id)
            ir.async_create_issue(
                self.hass,
                DOMAIN,
                issue_id,
                is_fixable=False,
                severity=ir.IssueSeverity.WARNING,
                translation_key=issue_id,
                translation_placeholders=placeholders,
            )
        raise BriefingLLMError(issue_id, **placeholders)

    @callback
    def _delete_ai_task_issues(self, keep: str | None = None) -> None:
        for issue_id in _AI_TASK_ISSUES:
            if issue_id != keep:
                ir.async_delete_issue(self.hass, DOMAIN, issue_id)

    @callback
    def _record_error(
        self, state: BriefingState, now: datetime, started: float, err: Exception
    ) -> None:
        state.last_error = str(err)
        self._finish_run(state, now, RESULT_ERROR, started)

    @callback
    def _finish_run(
        self, state: BriefingState, now: datetime, result: str, started: float
    ) -> None:
        state.last_run_at = now
        state.result = result
        state.duration_seconds = round(monotonic() - started, 2)
        self._publish(state.subentry_id)

    @callback
    def _publish(self, subentry_id: str) -> None:
        async_dispatcher_send(
            self.hass, SIGNAL_UPDATED.format(entry_id=self.entry.entry_id), subentry_id
        )

    @callback
    def async_restore(self, subentry_id: str, **values: Any) -> None:
        """Seed values restored from the state machine after a restart.

        Each sensor restores its own group of fields, keyed by `text` or
        `last_run_at`. A group is only seeded while its key field is unset, so
        a newer run is never overwritten.
        """
        state = self.states[subentry_id]
        if any(
            getattr(state, key) is not None
            for key in ("text", "last_run_at")
            if key in values
        ):
            return
        for key, value in values.items():
            setattr(state, key, value)
        self._publish(subentry_id)
