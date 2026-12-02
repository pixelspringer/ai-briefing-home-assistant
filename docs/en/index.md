# AI Briefing for Home Assistant

AI Briefing writes short briefings for your displays, speakers and phones, by default up to 300 characters. Each briefing is its own device with its own persons, entities, addressing, device prompt and schedule. The text is exposed with heading and formatting in the `markdown` attribute (for dashboard cards) and stripped of formatting in `plain_text` (for TTS and notifications).

> ### Good morning, Linda and Joachim ☀️
> Linda has **2 appointments** starting at **9 am**, Joachim is at the dentist at **10 am**, and Grandma turns **80** on Saturday. Outside it is **sunny at 8 °C** ☀️, up to **14 °C**.

![Briefing in a Markdown card](assets/screenshots/example-1-light.png#only-light){ width="480" }
![Briefing in a Markdown card](assets/screenshots/example-1-dark.png#only-dark){ width="480" }

## Features

- **One device per display or audience:** e.g. "Bedroom" for Joachim and Linda, "Linda" for her office.
- **Addressing:** for each briefing you choose which persons appear and who of them is addressed directly. Everyone else is mentioned in the third person.
- **Any entities per person or shared:** calendars provide appointments, weather the forecast, to-do lists open items. Any other entity provides its state, unit and a few short attributes.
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
