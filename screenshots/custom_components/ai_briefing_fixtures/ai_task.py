"""Fake AI Task entity: answers every briefing with a fixed text."""

from __future__ import annotations

from homeassistant.components.ai_task import (
    AITaskEntity,
    AITaskEntityFeature,
    GenDataTask,
    GenDataTaskResult,
)
from homeassistant.components.conversation import AssistantContent, ChatLog
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .data import texts


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Add the fake AI."""
    async_add_entities([FakeAITask(hass)])


class FakeAITask(AITaskEntity):
    """Returns the text stored for the briefing named in the task name."""

    _attr_supported_features = AITaskEntityFeature.GENERATE_DATA
    _attr_unique_id = "demo_ai"

    def __init__(self, hass: HomeAssistant) -> None:
        """Initialise."""
        super().__init__()
        self._texts = texts(hass)
        self._attr_name = self._texts["ai_task"]
        self.entity_id = "ai_task.demo_ai"

    async def _async_generate_data(
        self, task: GenDataTask, chat_log: ChatLog
    ) -> GenDataTaskResult:
        """Answer with the fixed text, e.g. for task "AI Briefing Bedroom"."""
        name = task.name.removeprefix("AI Briefing ").lower()
        text = self._texts["briefings"].get(name, self._texts["fallback"])
        chat_log.async_add_assistant_content_without_tools(
            AssistantContent(self.entity_id, text)
        )
        return GenDataTaskResult(conversation_id=chat_log.conversation_id, data=text)
