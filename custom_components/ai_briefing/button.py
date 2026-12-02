"""Buttons: generate now, and build the data block without the AI."""

from __future__ import annotations

from homeassistant.components.button import ButtonEntity
from homeassistant.config_entries import ConfigSubentry
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from . import BriefingConfigEntry
from .entity import BriefingEntity
from .manager import BriefingManager

PARALLEL_UPDATES = 0


async def async_setup_entry(
    hass: HomeAssistant,
    entry: BriefingConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the buttons of every briefing."""
    manager = entry.runtime_data
    for subentry_id, subentry in manager.briefings.items():
        async_add_entities(
            [
                BriefingGenerateButton(manager, subentry),
                BriefingPreviewButton(manager, subentry),
            ],
            config_subentry_id=subentry_id,
        )


class BriefingGenerateButton(BriefingEntity, ButtonEntity):
    """Generate the briefing now, even if nothing changed."""

    _attr_translation_key = "generate"

    def __init__(self, manager: BriefingManager, subentry: ConfigSubentry) -> None:
        """Initialise."""
        super().__init__(manager, subentry, "generate")

    async def async_press(self) -> None:
        """Handle the button press; errors carry a translated message."""
        await self.manager.async_generate(self._subentry_id)


class BriefingPreviewButton(BriefingEntity, ButtonEntity):
    """Diagnostics: build data block and prompt without calling the AI."""

    _attr_translation_key = "preview"
    _attr_entity_category = EntityCategory.DIAGNOSTIC
    _attr_entity_registry_enabled_default = False

    def __init__(self, manager: BriefingManager, subentry: ConfigSubentry) -> None:
        """Initialise."""
        super().__init__(manager, subentry, "preview")

    async def async_press(self) -> None:
        """Handle the button press."""
        await self.manager.async_preview(self._subentry_id)
