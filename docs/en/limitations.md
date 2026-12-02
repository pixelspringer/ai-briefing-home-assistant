# Limitations and languages

## Known limitations

- **One entry per Home Assistant.** AI Briefing can only be added once. Add as many briefings as you like to it; they share one AI Task entity and one global prompt. Formatting or content differences per briefing go into the device prompt.
- **Requires AI Task.** Briefings are written by an AI Task entity (Home Assistant 2026.3 or newer). The quality of the text, its length and the speed depend on the provider and model.
- **No live updates.** A briefing is only generated at the scheduled times, with the *Generate* button or the action `ai_briefing.generate`. Changes between two runs, e.g. a new appointment, appear with the next run. Skipped runs keep the old text, which is why the prompt should ask for clock times instead of relative times.
- **Short state.** The state of a Home Assistant entity holds at most 255 characters, so the briefing sensor shows the first 250 characters. The full text (up to 500 characters) is in the `markdown` and `plain_text` attributes, which are not stored in the recorder; the history only contains the shortened state.
- **Limited data per entity:** up to 8 appointments per calendar, 10 items per to-do list, 3 forecast days and 6 short attributes per entity, see [Prompt](prompt.md#limits-of-the-data-block).
- **Entity IDs follow the system language** at the time a briefing is added; changing the language later does not rename them.
- **No fact checking.** The AI can misread or invent things. The data block keeps the facts short and explicit, but the text is not verified.

## Supported languages

| Part | Languages |
| --- | --- |
| User interface (setup, options, entities, repairs, errors) | English, German |
| Data block and default prompt | German for a German system language, English for all others |
| Briefing text | any language the model speaks; set it in the global prompt, e.g. "Always answer in Spanish" |
| Documentation | English, [German](https://pixelspringer.github.io/ai-briefing-home-assistant/de/) |

Translations of the user interface are welcome: add `translations/<language>.json` with the same keys as `en.json`. A data block and default prompt for another language need changes in the code. See [CONTRIBUTING.md](https://github.com/pixelspringer/ai-briefing-home-assistant/blob/main/CONTRIBUTING.md#translations).
