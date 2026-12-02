"""Config flow without any input."""

from __future__ import annotations

from typing import Any

from homeassistant.config_entries import ConfigFlow, ConfigFlowResult

from .data import DOMAIN


class FixturesConfigFlow(ConfigFlow, domain=DOMAIN):
    """Create the single fixture entry."""

    VERSION = 1

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Create the entry right away."""
        return self.async_create_entry(title="AI Briefing fixtures", data={})
