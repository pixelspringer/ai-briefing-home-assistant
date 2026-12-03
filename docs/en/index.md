# AI Briefing for Home Assistant

**Personal, AI-written short briefings for Home Assistant.**

AI Briefing summarizes any Home Assistant entities you choose (such as appointments, weather, open to-dos, door and window states, lock status, etc.) into a friendly greeting and a few concise sentences—by default up to 300 characters—using an AI Task entity of your choice.

- **Built around people, not screens:** Every briefing is aimed at **one or more people** in your household—for example just for Linda, or for Linda and Joachim together. That is why setting up a briefing starts with choosing the people involved, deciding who is addressed directly, and assigning the relevant entities to each person (or as shared entities).
- **Independent of the output device:** It does not matter where or how the briefing is presented—on a Home Assistant dashboard (viewed on a **phone**, tablet or **wall display**), as a **push notification**, or without any dashboard at all via TTS over a **speaker**. Every briefing exposes both formatted `markdown` and clean `plain_text`.

> ### Good morning, Linda and Joachim ☀️
> Linda has **2 appointments** starting at **9 am**, Joachim is at the dentist at **10 am**, and Grandma turns **80** on Saturday. Outside it is **sunny at 8 °C** ☀️, up to **14 °C**.

![Briefing in a Markdown card](assets/screenshots/example-1-light.png#only-light){ width="480" }
![Briefing in a Markdown card](assets/screenshots/example-1-dark.png#only-dark){ width="480" }

## Features

- **One briefing per person or group of people:** each briefing is set up as its own Home Assistant device—e.g. one just for Linda and another for Joachim and Linda together, each with its own entities, addressing, device prompt and schedule.
- **Addressing:** for each briefing you choose from the selected people who is addressed directly. Everyone else is mentioned in the third person.
- **Freely selectable entities per person or shared:** any entity provides its state, unit and a few short attributes, while calendars, weather and to-do lists automatically include upcoming appointments, forecasts and open items.
- **Calendar lookahead:** each calendar can look further ahead than the time window, e.g. 7 days for a birthday calendar.
- **Schedule:** interval from 30 minutes to daily. If neither the data nor the part of the day changed since the last run, the AI is not called.
- **Fully editable prompts:** the code only provides facts. Role, addressing and content live in the global prompt; formatting (Markdown heading, bold values and emojis) lives in the device prompt.
- **Action `ai_briefing.generate`:** generates briefings on demand and returns both `text` (Markdown) and `plain_text` (clean text for TTS and push notifications).
- **Diagnostics:** view the data block and prompt per briefing, even without calling the AI.
- **No AI call on restart:** the last text is restored.

## Requirements

- Home Assistant **2026.3** or newer
- An [AI Task](https://www.home-assistant.io/integrations/ai_task/) entity, e.g. from OpenAI, Google Gemini, Anthropic or Ollama

AI Briefing sends the selected data to the provider of this AI Task entity. Read [Privacy and costs](privacy.md) before choosing one.

## Next steps

1. [Install](installation.md) the integration.
2. [Set up](setup.md) the main entry and your first briefing.
3. Put it on a dashboard or into an automation with the [examples](examples.md).

Something does not work? See [Troubleshooting](troubleshooting.md) and [Limitations and languages](limitations.md).

!!! info "Always up to date"
    Every screenshot on this site is taken automatically from the current Home Assistant release with the examples of the repository. If an example breaks, the build fails before the site is published.

## Support and contributing

- Questions, bug reports and feature requests: [issue forms](https://github.com/pixelspringer/ai-briefing-home-assistant/issues/new/choose), see also [SUPPORT.md](https://github.com/pixelspringer/ai-briefing-home-assistant/blob/main/SUPPORT.md).
- Security vulnerabilities: [SECURITY.md](https://github.com/pixelspringer/ai-briefing-home-assistant/blob/main/SECURITY.md).
- Contributing code, documentation or translations: [CONTRIBUTING.md](https://github.com/pixelspringer/ai-briefing-home-assistant/blob/main/CONTRIBUTING.md).
- Release notes: [GitHub Releases](https://github.com/pixelspringer/ai-briefing-home-assistant/releases).
