"""The AI Briefing integration: short AI generated briefings per display."""

from __future__ import annotations

from typing import Any

from homeassistant.config_entries import ConfigEntry, ConfigEntryState
from homeassistant.const import Platform
from homeassistant.core import (
    HomeAssistant,
    ServiceCall,
    ServiceResponse,
    SupportsResponse,
)
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError
from homeassistant.helpers import config_validation as cv, entity_registry as er
from homeassistant.helpers.service import async_extract_entity_ids
from homeassistant.helpers.typing import ConfigType
from homeassistant.loader import async_get_integration
import voluptuous as vol

from .const import DOMAIN, SERVICE_GENERATE
from .llm import BriefingLLMError
from .manager import BriefingManager, BriefingState
from .prompt import to_plain_text

PLATFORMS: list[Platform] = [Platform.BUTTON, Platform.SENSOR]

CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)

type BriefingConfigEntry = ConfigEntry[BriefingManager]

SERVICE_SCHEMA = vol.Schema(cv.TARGET_SERVICE_FIELDS)

_TARGET_KEYS = ("entity_id", "device_id", "area_id", "floor_id", "label_id")


def _loaded_entries(hass: HomeAssistant) -> list[BriefingConfigEntry]:
    return [
        e
        for e in hass.config_entries.async_entries(DOMAIN)
        if e.state is ConfigEntryState.LOADED
    ]


async def _targets(
    hass: HomeAssistant, call: ServiceCall
) -> list[tuple[BriefingManager, str]]:
    """Briefings addressed by the call; without a target all of them."""
    entries = _loaded_entries(hass)
    if not any(call.data.get(key) for key in _TARGET_KEYS):
        return [
            (entry.runtime_data, sid)
            for entry in entries
            for sid in entry.runtime_data.briefings
        ]
    managers = {entry.entry_id: entry.runtime_data for entry in entries}
    registry = er.async_get(hass)
    targets: list[tuple[BriefingManager, str]] = []
    for entity_id in sorted(await async_extract_entity_ids(call)):
        reg = registry.async_get(entity_id)
        if reg is None or reg.platform != DOMAIN or reg.config_subentry_id is None:
            continue
        manager = managers.get(reg.config_entry_id or "")
        if manager is None:
            continue
        target = (manager, reg.config_subentry_id)
        if target not in targets:
            targets.append(target)
    return targets


def _result(state: BriefingState, error: str | None) -> dict[str, Any]:
    return {
        "name": state.name,
        "text": state.text,
        "plain_text": to_plain_text(state.text) if state.text is not None else None,
        "generated_at": state.generated_at.isoformat() if state.generated_at else None,
        "truncated": state.truncated,
        "addressed": state.addressed,
        "error": error,
    }


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    """Register the ai_briefing.generate action."""

    async def _handle_generate(call: ServiceCall) -> ServiceResponse:
        targets = await _targets(hass, call)
        if not targets:
            raise ServiceValidationError(
                translation_domain=DOMAIN, translation_key="no_briefing"
            )
        results = []
        errors: list[str] = []
        for manager, subentry_id in targets:
            try:
                state = await manager.async_generate(subentry_id)
            except BriefingLLMError as err:
                state = manager.states[subentry_id]
                errors.append(f"{state.name}: {err}" if len(targets) > 1 else str(err))
                results.append(_result(state, str(err)))
            else:
                results.append(_result(state, None))
        if len(errors) == len(targets):
            raise HomeAssistantError(
                translation_domain=DOMAIN,
                translation_key="generation_failed",
                translation_placeholders={"error": "; ".join(errors)},
            )
        if not call.return_response:
            return None
        response: dict[str, Any] = {"briefings": results}
        if len(results) == 1:
            response["text"] = results[0]["text"]
            response["plain_text"] = results[0]["plain_text"]
        return response

    hass.services.async_register(
        DOMAIN,
        SERVICE_GENERATE,
        _handle_generate,
        # probatio (HA 2026.10+) accepts voluptuous schemas at runtime only
        schema=SERVICE_SCHEMA,  # type: ignore[arg-type, unused-ignore]
        supports_response=SupportsResponse.OPTIONAL,
    )
    return True


async def async_setup_entry(hass: HomeAssistant, entry: BriefingConfigEntry) -> bool:
    """Set up AI Briefing from a config entry."""
    integration = await async_get_integration(hass, DOMAIN)
    version = str(integration.version) if integration.version else None
    manager = BriefingManager(hass, entry, version)
    entry.runtime_data = manager
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    manager.async_start()
    entry.async_on_unload(manager.async_stop)
    entry.async_on_unload(entry.add_update_listener(_async_update_listener))
    return True


async def _async_update_listener(
    hass: HomeAssistant, entry: BriefingConfigEntry
) -> None:
    """Reload when the options or a briefing (subentry) change."""
    await hass.config_entries.async_reload(entry.entry_id)


async def async_unload_entry(hass: HomeAssistant, entry: BriefingConfigEntry) -> bool:
    """Unload a config entry."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
