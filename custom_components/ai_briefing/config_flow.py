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
    CONF_EXTRA_PROMPT_MODE,
    CONF_GLOBAL_PROMPT,
    CONF_GLOBAL_PROMPT_MODE,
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
    DOCS_PROMPT_URL_DE,
    DOCS_PROMPT_URL_EN,
    DOMAIN,
    EXTRA_PROMPT_MODES,
    GLOBAL_PROMPT_MODES,
    INTERVALS,
    MAX_MAX_CHARS,
    MIN_MAX_CHARS,
    PROMPT_MODE_CUSTOM,
    PROMPT_MODE_DEFAULT,
    PROMPT_MODE_NONE,
    SUBENTRY_BRIEFING,
)
from .llm import default_ai_task_entity
from .prompt import is_german


def default_global_prompt(language: str | None) -> str:
    """Default text of the global prompt for the HA language."""
    return DEFAULT_GLOBAL_PROMPT_DE if is_german(language) else DEFAULT_GLOBAL_PROMPT_EN


def default_extra_prompt(language: str | None) -> str:
    """Default text of the device prompt for the HA language."""
    return DEFAULT_EXTRA_PROMPT_DE if is_german(language) else DEFAULT_EXTRA_PROMPT_EN


def prompt_docs_url(language: str | None) -> str:
    """Documentation URL showing the default prompts for copy & paste."""
    return DOCS_PROMPT_URL_DE if is_german(language) else DOCS_PROMPT_URL_EN


def _suggested(values: dict[str, Any]) -> dict[str, Any]:
    """Suggested values without empty ones, so those fields stay blank.

    Optional fields are pre-filled via suggested_value instead of default so
    they can still be cleared.
    """
    return {
        key: value for key, value in values.items() if value not in (None, "", [], {})
    }


def _resolve_prompt(
    user_input: dict[str, Any],
    *,
    mode_key: str,
    text_key: str,
    prev_mode: str,
    default_text: str,
) -> tuple[str, str, str | None]:
    """Resolve (mode, stored_text, error) from a prompt mode dropdown and text box."""
    chosen = str(user_input.get(mode_key) or PROMPT_MODE_DEFAULT)
    text = str(user_input.get(text_key) or "").strip()
    if chosen == PROMPT_MODE_NONE:
        return PROMPT_MODE_NONE, "", None
    if chosen == PROMPT_MODE_CUSTOM:
        if not text:
            return PROMPT_MODE_CUSTOM, "", "prompt_required"
        return PROMPT_MODE_CUSTOM, text, None
    if prev_mode == PROMPT_MODE_DEFAULT and text and text != default_text.strip():
        return PROMPT_MODE_CUSTOM, text, None
    return PROMPT_MODE_DEFAULT, "", None


def _entry_schema(current: dict[str, Any], *, prev_mode: str) -> vol.Schema:
    """Main entry form without suggested values."""
    mode = current.get(CONF_GLOBAL_PROMPT_MODE) or prev_mode
    return vol.Schema(
        {
            vol.Optional(CONF_AI_TASK_ENTITY): selector.EntitySelector(
                selector.EntitySelectorConfig(domain="ai_task")
            ),
            vol.Required(CONF_GLOBAL_PROMPT_MODE, default=mode): (
                selector.SelectSelector(
                    selector.SelectSelectorConfig(
                        options=GLOBAL_PROMPT_MODES,
                        translation_key=CONF_GLOBAL_PROMPT_MODE,
                        mode=selector.SelectSelectorMode.DROPDOWN,
                    )
                )
            ),
            vol.Optional(CONF_GLOBAL_PROMPT): selector.TextSelector(
                selector.TextSelectorConfig(multiline=True)
            ),
        }
    )


def _entry_suggestions(current: dict[str, Any], language: str | None) -> dict[str, Any]:
    """Suggested values of the main entry form."""
    return _suggested(
        {
            CONF_AI_TASK_ENTITY: current.get(CONF_AI_TASK_ENTITY),
            CONF_GLOBAL_PROMPT: current.get(CONF_GLOBAL_PROMPT)
            or default_global_prompt(language),
        }
    )


def _validate_entry(
    hass: HomeAssistant,
    user_input: dict[str, Any],
    *,
    prev_mode: str,
) -> tuple[dict[str, Any], dict[str, str]]:
    """Validate and normalise main entry input."""
    errors: dict[str, str] = {}
    if not (user_input.get(CONF_AI_TASK_ENTITY) or default_ai_task_entity(hass)):
        errors[CONF_AI_TASK_ENTITY] = "ai_task_required"
    mode, prompt, prompt_err = _resolve_prompt(
        user_input,
        mode_key=CONF_GLOBAL_PROMPT_MODE,
        text_key=CONF_GLOBAL_PROMPT,
        prev_mode=prev_mode,
        default_text=default_global_prompt(hass.config.language),
    )
    if prompt_err:
        errors[CONF_GLOBAL_PROMPT] = prompt_err
    cleaned: dict[str, Any] = {}
    if entity := user_input.get(CONF_AI_TASK_ENTITY):
        cleaned[CONF_AI_TASK_ENTITY] = entity
    if mode == PROMPT_MODE_CUSTOM and prompt:
        cleaned[CONF_GLOBAL_PROMPT] = prompt
    return cleaned, errors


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
        language = self.hass.config.language
        errors: dict[str, str] = {}
        if user_input is not None:
            cleaned, errors = _validate_entry(
                self.hass, user_input, prev_mode=PROMPT_MODE_DEFAULT
            )
            if not errors:
                return self.async_create_entry(
                    title="AI Briefing", data={}, options=cleaned
                )
        current = user_input or {}
        return self.async_show_form(
            step_id="user",
            data_schema=self.add_suggested_values_to_schema(
                _entry_schema(  # type: ignore[arg-type, unused-ignore]
                    current, prev_mode=PROMPT_MODE_DEFAULT
                ),
                _entry_suggestions(current, language),
            ),
            errors=errors,
            description_placeholders={"prompt_docs_url": prompt_docs_url(language)},
        )


class BriefingOptionsFlow(OptionsFlow):
    """Change the AI Task entity and the global prompt."""

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Single step."""
        language = self.hass.config.language
        prev_mode = (
            PROMPT_MODE_CUSTOM
            if self.config_entry.options.get(CONF_GLOBAL_PROMPT)
            else PROMPT_MODE_DEFAULT
        )
        errors: dict[str, str] = {}
        if user_input is not None:
            cleaned, errors = _validate_entry(
                self.hass, user_input, prev_mode=prev_mode
            )
            if not errors:
                return self.async_create_entry(data=cleaned)
        current = user_input or dict(self.config_entry.options)
        return self.async_show_form(
            step_id="init",
            data_schema=self.add_suggested_values_to_schema(
                _entry_schema(  # type: ignore[arg-type, unused-ignore]
                    current, prev_mode=prev_mode
                ),
                _entry_suggestions(current, language),
            ),
            errors=errors,
            description_placeholders={"prompt_docs_url": prompt_docs_url(language)},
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
                vol.Optional(CONF_PERSONS): selector.EntitySelector(
                    selector.EntitySelectorConfig(domain="person", multiple=True)
                ),
            }
        )
        return self.async_show_form(
            step_id="basics",
            data_schema=self.add_suggested_values_to_schema(
                schema,  # type: ignore[arg-type, unused-ignore]
                _suggested({CONF_PERSONS: current.get(CONF_PERSONS)}),
            ),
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
        schema = vol.Schema(
            {
                vol.Optional(key): selector.EntitySelector(
                    selector.EntitySelectorConfig(multiple=True)
                )
                for key in [*labels, CONF_SHARED_ENTITIES]
            }
        )
        suggestions = {label: mapping.get(person) for label, person in labels.items()}
        suggestions[CONF_SHARED_ENTITIES] = self._data.get(CONF_SHARED_ENTITIES)
        return self.async_show_form(
            step_id="entities",
            data_schema=self.add_suggested_values_to_schema(
                schema,  # type: ignore[arg-type, unused-ignore]
                _suggested(suggestions),
            ),
        )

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
                vol.Optional(label): selector.DurationSelector(
                    selector.DurationSelectorConfig(enable_day=True)
                )
                for label in self._labels
            }
        )
        return self.async_show_form(
            step_id="lookahead",
            data_schema=self.add_suggested_values_to_schema(
                schema,  # type: ignore[arg-type, unused-ignore]
                {
                    label: _hours_to_duration(previous[calendar])
                    for label, calendar in self._labels.items()
                    if calendar in previous
                },
            ),
        )

    async def async_step_text(
        self, user_input: dict[str, Any] | None = None
    ) -> SubentryFlowResult:
        """Device prompt, length, time window and schedule."""
        language = self.hass.config.language
        prev_mode = self._prev_extra_prompt_mode()
        errors: dict[str, str] = {}
        if user_input is not None:
            mode, extra_prompt, prompt_err = _resolve_prompt(
                user_input,
                mode_key=CONF_EXTRA_PROMPT_MODE,
                text_key=CONF_EXTRA_PROMPT,
                prev_mode=prev_mode,
                default_text=default_extra_prompt(language),
            )
            if prompt_err:
                errors[CONF_EXTRA_PROMPT] = prompt_err
            else:
                self._data[CONF_EXTRA_PROMPT_MODE] = mode
                self._data[CONF_EXTRA_PROMPT] = extra_prompt
                self._data[CONF_MAX_CHARS] = int(user_input[CONF_MAX_CHARS])
                self._data[CONF_WINDOW_HOURS] = int(user_input[CONF_WINDOW_HOURS])
                self._data[CONF_INTERVAL] = str(user_input[CONF_INTERVAL])
                self._data[CONF_START_TIME] = str(user_input[CONF_START_TIME])
                return self._finish()
        current = user_input or self._data
        mode_default = current.get(CONF_EXTRA_PROMPT_MODE) or prev_mode
        schema = vol.Schema(
            {
                vol.Required(CONF_EXTRA_PROMPT_MODE, default=mode_default): (
                    selector.SelectSelector(
                        selector.SelectSelectorConfig(
                            options=EXTRA_PROMPT_MODES,
                            translation_key=CONF_EXTRA_PROMPT_MODE,
                            mode=selector.SelectSelectorMode.DROPDOWN,
                        )
                    )
                ),
                vol.Optional(CONF_EXTRA_PROMPT): selector.TextSelector(
                    selector.TextSelectorConfig(multiline=True)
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
        return self.async_show_form(
            step_id="text",
            data_schema=self.add_suggested_values_to_schema(
                schema,  # type: ignore[arg-type, unused-ignore]
                _suggested(
                    {
                        CONF_EXTRA_PROMPT: current.get(CONF_EXTRA_PROMPT)
                        or default_extra_prompt(language)
                    }
                ),
            ),
            errors=errors,
            description_placeholders={"prompt_docs_url": prompt_docs_url(language)},
        )

    # ------------------------------------------------------------------ helpers
    def _prev_extra_prompt_mode(self) -> str:
        """Previously saved mode of the device prompt."""
        if not self._reconfigure:
            return PROMPT_MODE_DEFAULT
        saved = self._data.get(CONF_EXTRA_PROMPT_MODE)
        if saved in EXTRA_PROMPT_MODES:
            return str(saved)
        if str(self._data.get(CONF_EXTRA_PROMPT) or "").strip():
            return PROMPT_MODE_CUSTOM
        return PROMPT_MODE_DEFAULT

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
