"""Config flow, options flow and briefing subentry flow for AI Briefing."""

from __future__ import annotations

from typing import Any

from homeassistant.config_entries import (
    ConfigEntry,
    ConfigFlow,
    ConfigFlowResult,
    ConfigSubentryFlow,
    OptionsFlow,
    SubentryFlowResult,
)
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import selector
from homeassistant.util import slugify

# HA 2026.10+ types flows with probatio but still accepts voluptuous schemas;
# voluptuous keeps HA 2026.3 working, hence the targeted arg-type ignores.
import voluptuous as vol

from .collector import friendly_name
from .const import (
    CONF_ADDRESSED,
    CONF_AI_TASK_ENTITY,
    CONF_CALENDAR_LOOKAHEAD,
    CONF_EXTRA_PROMPT,
    CONF_GLOBAL_PROMPT,
    CONF_INTERVAL,
    CONF_MAX_CHARS,
    CONF_NAME,
    CONF_PERSON_ENTITIES,
    CONF_PERSONS,
    CONF_SHARED_ENTITIES,
    CONF_START_TIME,
    CONF_WINDOW_HOURS,
    DEFAULT_GLOBAL_PROMPT_DE,
    DEFAULT_GLOBAL_PROMPT_EN,
    DEFAULT_INTERVAL,
    DEFAULT_MAX_CHARS,
    DEFAULT_START_TIME,
    DEFAULT_WINDOW_HOURS,
    DOMAIN,
    INTERVALS,
    MAX_MAX_CHARS,
    MIN_MAX_CHARS,
    SUBENTRY_BRIEFING,
)
from .llm import default_ai_task_entity
from .prompt import is_german


def default_global_prompt(language: str | None) -> str:
    """Default text of the global prompt for the HA language."""
    return DEFAULT_GLOBAL_PROMPT_DE if is_german(language) else DEFAULT_GLOBAL_PROMPT_EN


def _opt(key: str, value: Any) -> vol.Optional:
    """Optional field pre-filled via suggested_value so it can be cleared."""
    if value in (None, "", [], {}):
        return vol.Optional(key)
    return vol.Optional(key, description={"suggested_value": value})


def _entry_schema(current: dict[str, Any], language: str | None) -> vol.Schema:
    return vol.Schema(
        {
            _opt(
                CONF_AI_TASK_ENTITY, current.get(CONF_AI_TASK_ENTITY)
            ): selector.EntitySelector(selector.EntitySelectorConfig(domain="ai_task")),
            _opt(
                CONF_GLOBAL_PROMPT,
                current.get(CONF_GLOBAL_PROMPT) or default_global_prompt(language),
            ): selector.TextSelector(selector.TextSelectorConfig(multiline=True)),
        }
    )


def _entry_errors(hass: HomeAssistant, user_input: dict[str, Any]) -> dict[str, str]:
    """Without an AI Task entity, Home Assistant needs a default one."""
    if user_input.get(CONF_AI_TASK_ENTITY) or default_ai_task_entity(hass):
        return {}
    return {CONF_AI_TASK_ENTITY: "ai_task_required"}


def _clean_entry(user_input: dict[str, Any]) -> dict[str, Any]:
    """Drop empty values: no entity means the HA default, no prompt the default text."""
    data = dict(user_input)
    if not data.get(CONF_AI_TASK_ENTITY):
        data.pop(CONF_AI_TASK_ENTITY, None)
    if not str(data.get(CONF_GLOBAL_PROMPT) or "").strip():
        data.pop(CONF_GLOBAL_PROMPT, None)
    return data


class BriefingConfigFlow(ConfigFlow, domain=DOMAIN):
    """Initial setup: AI Task entity and global prompt."""

    VERSION = 1
    MINOR_VERSION = 1

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> OptionsFlow:
        """Options flow."""
        return BriefingOptionsFlow()

    @classmethod
    @callback
    def async_get_supported_subentry_types(
        cls, config_entry: ConfigEntry
    ) -> dict[str, type[ConfigSubentryFlow]]:
        """Each briefing is a subentry with its own device."""
        return {SUBENTRY_BRIEFING: BriefingSubentryFlow}

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Choose the AI Task entity and the global prompt."""
        errors: dict[str, str] = {}
        if user_input is not None and not (
            errors := _entry_errors(self.hass, user_input)
        ):
            return self.async_create_entry(
                title="AI Briefing", data={}, options=_clean_entry(user_input)
            )
        return self.async_show_form(
            step_id="user",
            data_schema=_entry_schema(user_input or {}, self.hass.config.language),  # type: ignore[arg-type, unused-ignore]
            errors=errors,
        )


class BriefingOptionsFlow(OptionsFlow):
    """Change the AI Task entity and the global prompt."""

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Single step."""
        errors: dict[str, str] = {}
        if user_input is not None and not (
            errors := _entry_errors(self.hass, user_input)
        ):
            return self.async_create_entry(data=_clean_entry(user_input))
        return self.async_show_form(
            step_id="init",
            data_schema=_entry_schema(  # type: ignore[arg-type, unused-ignore]
                user_input or dict(self.config_entry.options),
                self.hass.config.language,
            ),
            errors=errors,
        )


def _unique_labels(hass: HomeAssistant, entity_ids: list[str]) -> dict[str, str]:
    """Map a unique, human readable field label to each entity id."""
    labels: dict[str, str] = {}
    for entity_id in entity_ids:
        label = friendly_name(hass, entity_id)
        if label in labels:
            label = f"{label} ({entity_id})"
        labels[label] = entity_id
    return labels


def _hours_to_duration(hours: int) -> dict[str, int]:
    return {"days": hours // 24, "hours": hours % 24, "minutes": 0}


def _duration_to_hours(value: dict[str, Any]) -> int:
    """Whole hours of a duration; 0 means: use the time window."""
    hours = (
        float(value.get("days") or 0) * 24
        + float(value.get("hours") or 0)
        + float(value.get("minutes") or 0) / 60
    )
    return max(1, round(hours)) if hours > 0 else 0


class BriefingSubentryFlow(ConfigSubentryFlow):
    """Add or edit a briefing in five steps.

    1 basics (name, persons) · 2 addressing · 3 entities · 4 calendar
    lookahead (only with calendars) · 5 text and schedule
    """

    def __init__(self) -> None:
        """Initialise."""
        self._data: dict[str, Any] = {}
        self._labels: dict[str, str] = {}
        self._reconfigure = False

    # ------------------------------------------------------------- entry points
    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> SubentryFlowResult:
        """Add a new briefing."""
        return await self.async_step_basics(user_input)

    async def async_step_reconfigure(
        self, user_input: dict[str, Any] | None = None
    ) -> SubentryFlowResult:
        """Edit an existing briefing with the same steps."""
        self._reconfigure = True
        self._data = dict(self._get_reconfigure_subentry().data)
        return await self.async_step_basics()

    # -------------------------------------------------------------------- steps
    async def async_step_basics(
        self, user_input: dict[str, Any] | None = None
    ) -> SubentryFlowResult:
        """Name and persons."""
        errors: dict[str, str] = {}
        if user_input is not None:
            name = str(user_input.get(CONF_NAME, "")).strip()
            if not name:
                errors[CONF_NAME] = "name_required"
            elif self._name_taken(name):
                errors[CONF_NAME] = "name_exists"
            else:
                persons = list(user_input.get(CONF_PERSONS) or [])
                self._data[CONF_NAME] = name
                self._data[CONF_PERSONS] = persons
                if persons:
                    return await self.async_step_addressing()
                self._data[CONF_ADDRESSED] = []
                return await self.async_step_entities()
        current = user_input or self._data
        schema = vol.Schema(
            {
                vol.Required(CONF_NAME, default=current.get(CONF_NAME, "")): str,
                _opt(CONF_PERSONS, current.get(CONF_PERSONS)): selector.EntitySelector(
                    selector.EntitySelectorConfig(domain="person", multiple=True)
                ),
            }
        )
        return self.async_show_form(
            step_id="basics",
            data_schema=schema,  # type: ignore[arg-type, unused-ignore]
            errors=errors,
        )

    async def async_step_addressing(
        self, user_input: dict[str, Any] | None = None
    ) -> SubentryFlowResult:
        """Who is addressed directly, chosen from the persons of step 1."""
        persons = self._data[CONF_PERSONS]
        if user_input is not None:
            addressed = list(user_input.get(CONF_ADDRESSED) or [])
            self._data[CONF_ADDRESSED] = [p for p in persons if p in addressed]
            return await self.async_step_entities()
        previous = [p for p in self._data.get(CONF_ADDRESSED) or [] if p in persons]
        schema = vol.Schema(
            {
                vol.Optional(
                    CONF_ADDRESSED, default=previous or list(persons)
                ): selector.SelectSelector(
                    selector.SelectSelectorConfig(
                        options=[
                            selector.SelectOptionDict(
                                value=p, label=friendly_name(self.hass, p)
                            )
                            for p in persons
                        ],
                        multiple=True,
                        mode=selector.SelectSelectorMode.LIST,
                    )
                )
            }
        )
        return self.async_show_form(step_id="addressing", data_schema=schema)  # type: ignore[arg-type, unused-ignore]

    async def async_step_entities(
        self, user_input: dict[str, Any] | None = None
    ) -> SubentryFlowResult:
        """Any entities per person plus shared entities."""
        labels = _unique_labels(self.hass, self._data[CONF_PERSONS])
        if user_input is not None:
            self._data[CONF_PERSON_ENTITIES] = {
                person: list(user_input.get(label) or [])
                for label, person in labels.items()
            }
            self._data[CONF_SHARED_ENTITIES] = list(
                user_input.get(CONF_SHARED_ENTITIES) or []
            )
            if self._calendars():
                return await self.async_step_lookahead()
            self._data[CONF_CALENDAR_LOOKAHEAD] = {}
            return await self.async_step_text()
        mapping = self._data.get(CONF_PERSON_ENTITIES) or {}
        fields: dict[Any, Any] = {
            _opt(label, mapping.get(person)): selector.EntitySelector(
                selector.EntitySelectorConfig(multiple=True)
            )
            for label, person in labels.items()
        }
        fields[_opt(CONF_SHARED_ENTITIES, self._data.get(CONF_SHARED_ENTITIES))] = (
            selector.EntitySelector(selector.EntitySelectorConfig(multiple=True))
        )
        return self.async_show_form(step_id="entities", data_schema=vol.Schema(fields))  # type: ignore[arg-type, unused-ignore]

    async def async_step_lookahead(
        self, user_input: dict[str, Any] | None = None
    ) -> SubentryFlowResult:
        """How far ahead each calendar looks; empty means the time window."""
        self._labels = _unique_labels(self.hass, self._calendars())
        if user_input is not None:
            self._data[CONF_CALENDAR_LOOKAHEAD] = {
                calendar: hours
                for label, calendar in self._labels.items()
                if user_input.get(label)
                and (hours := _duration_to_hours(user_input[label]))
            }
            return await self.async_step_text()
        previous = self._data.get(CONF_CALENDAR_LOOKAHEAD) or {}
        schema = vol.Schema(
            {
                _opt(
                    label,
                    _hours_to_duration(previous[calendar])
                    if calendar in previous
                    else None,
                ): selector.DurationSelector(
                    selector.DurationSelectorConfig(enable_day=True)
                )
                for label, calendar in self._labels.items()
            }
        )
        return self.async_show_form(step_id="lookahead", data_schema=schema)  # type: ignore[arg-type, unused-ignore]

    async def async_step_text(
        self, user_input: dict[str, Any] | None = None
    ) -> SubentryFlowResult:
        """Extra prompt, length, time window and schedule."""
        if user_input is not None:
            self._data[CONF_EXTRA_PROMPT] = str(
                user_input.get(CONF_EXTRA_PROMPT) or ""
            ).strip()
            self._data[CONF_MAX_CHARS] = int(user_input[CONF_MAX_CHARS])
            self._data[CONF_WINDOW_HOURS] = int(user_input[CONF_WINDOW_HOURS])
            self._data[CONF_INTERVAL] = str(user_input[CONF_INTERVAL])
            self._data[CONF_START_TIME] = str(user_input[CONF_START_TIME])
            return self._finish()
        current = self._data
        schema = vol.Schema(
            {
                _opt(CONF_EXTRA_PROMPT, current.get(CONF_EXTRA_PROMPT)): (
                    selector.TextSelector(selector.TextSelectorConfig(multiline=True))
                ),
                vol.Required(
                    CONF_MAX_CHARS,
                    default=current.get(CONF_MAX_CHARS, DEFAULT_MAX_CHARS),
                ): selector.NumberSelector(
                    selector.NumberSelectorConfig(
                        min=MIN_MAX_CHARS,
                        max=MAX_MAX_CHARS,
                        step=10,
                        mode=selector.NumberSelectorMode.SLIDER,
                    )
                ),
                vol.Required(
                    CONF_WINDOW_HOURS,
                    default=current.get(CONF_WINDOW_HOURS, DEFAULT_WINDOW_HOURS),
                ): selector.NumberSelector(
                    selector.NumberSelectorConfig(
                        min=1,
                        max=168,
                        step=1,
                        unit_of_measurement="h",
                        mode=selector.NumberSelectorMode.BOX,
                    )
                ),
                vol.Required(
                    CONF_INTERVAL, default=current.get(CONF_INTERVAL, DEFAULT_INTERVAL)
                ): selector.SelectSelector(
                    selector.SelectSelectorConfig(
                        options=INTERVALS,
                        translation_key=CONF_INTERVAL,
                        mode=selector.SelectSelectorMode.DROPDOWN,
                    )
                ),
                vol.Required(
                    CONF_START_TIME,
                    default=current.get(CONF_START_TIME, DEFAULT_START_TIME),
                ): selector.TimeSelector(),
            }
        )
        return self.async_show_form(step_id="text", data_schema=schema)  # type: ignore[arg-type, unused-ignore]

    # ------------------------------------------------------------------ helpers
    def _calendars(self) -> list[str]:
        """All selected calendar entities, in order, without duplicates."""
        entity_ids = [
            eid
            for person in self._data.get(CONF_PERSONS) or []
            for eid in (self._data.get(CONF_PERSON_ENTITIES) or {}).get(person, [])
        ] + list(self._data.get(CONF_SHARED_ENTITIES) or [])
        return list(dict.fromkeys(e for e in entity_ids if e.startswith("calendar.")))

    def _name_taken(self, name: str) -> bool:
        slug = slugify(name)
        own = (
            self._get_reconfigure_subentry().subentry_id if self._reconfigure else None
        )
        return any(
            slugify(sub.data.get(CONF_NAME) or sub.title) == slug
            for sid, sub in self._get_entry().subentries.items()
            if sub.subentry_type == SUBENTRY_BRIEFING and sid != own
        )

    def _finish(self) -> SubentryFlowResult:
        name = self._data[CONF_NAME]
        if self._reconfigure:
            return self.async_update_and_abort(
                self._get_entry(),
                self._get_reconfigure_subentry(),
                title=name,
                data=self._data,
                unique_id=slugify(name),
            )
        return self.async_create_entry(
            title=name, data=self._data, unique_id=slugify(name)
        )
