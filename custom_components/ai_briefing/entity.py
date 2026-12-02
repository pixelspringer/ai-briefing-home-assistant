"""Base entity for AI Briefing."""

from __future__ import annotations

from homeassistant.config_entries import ConfigSubentry
from homeassistant.core import callback
from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.dispatcher import async_dispatcher_connect
from homeassistant.helpers.entity import Entity

from .const import CONF_NAME, DOMAIN, SIGNAL_UPDATED
from .manager import BriefingManager, BriefingState


class BriefingEntity(Entity):
    """Entity belonging to one briefing device (subentry)."""

    _attr_has_entity_name = True
    _attr_should_poll = False

    def __init__(
        self, manager: BriefingManager, subentry: ConfigSubentry, key: str
    ) -> None:
        """Initialise."""
        self.manager = manager
        self._subentry_id = subentry.subentry_id
        self._attr_unique_id = f"{subentry.subentry_id}_{key}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, subentry.subentry_id)},
            name=f"AI Briefing {subentry.data.get(CONF_NAME) or subentry.title}",
            manufacturer="Pixelspringer",
            model="AI Briefing",
            sw_version=manager.version,
            entry_type=DeviceEntryType.SERVICE,
        )

    @property
    def briefing(self) -> BriefingState:
        """State of this entity's briefing."""
        return self.manager.states[self._subentry_id]

    async def async_added_to_hass(self) -> None:
        """Follow updates of this briefing."""
        await super().async_added_to_hass()
        self.async_on_remove(
            async_dispatcher_connect(
                self.hass,
                SIGNAL_UPDATED.format(entry_id=self.manager.entry.entry_id),
                self._handle_update,
            )
        )

    @callback
    def _handle_update(self, subentry_id: str) -> None:
        if subentry_id == self._subentry_id:
            self.async_write_ha_state()
