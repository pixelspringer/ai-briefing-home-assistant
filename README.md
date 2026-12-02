# AI Briefing for Home Assistant

[![CI](https://github.com/pixelspringer/ai-briefing-home-assistant/actions/workflows/ci.yaml/badge.svg)](https://github.com/pixelspringer/ai-briefing-home-assistant/actions/workflows/ci.yaml)
[![Validate](https://github.com/pixelspringer/ai-briefing-home-assistant/actions/workflows/validate.yaml/badge.svg)](https://github.com/pixelspringer/ai-briefing-home-assistant/actions/workflows/validate.yaml)
[![Release](https://img.shields.io/github/v/release/pixelspringer/ai-briefing-home-assistant)](https://github.com/pixelspringer/ai-briefing-home-assistant/releases)
[![HACS Custom](https://img.shields.io/badge/HACS-Custom-41BDF5.svg)](https://hacs.xyz/docs/faq/custom_repositories)
![Home Assistant](https://img.shields.io/badge/Home%20Assistant-2026.3%2B-41BDF5)
[![License](https://img.shields.io/github/license/pixelspringer/ai-briefing-home-assistant)](https://github.com/pixelspringer/ai-briefing-home-assistant/blob/main/LICENSE)

Short, AI-written briefings for your wall displays, speakers and phones. AI Briefing collects appointments, weather, to-dos and any other entity for the people you choose, and an AI Task entity of your choice turns them into a friendly Markdown greeting and a few concise sentences (by default up to 300 characters).

> ### Good morning, Linda and Joachim ☀️
> Linda has **2 appointments** starting at **9 am**, Joachim is at the dentist at **10 am**, and Grandma turns **80** on Saturday. Outside it is **sunny at 8 °C** ☀️, up to **14 °C**.

<img alt="Briefing in a Markdown card" src="https://pixelspringer.github.io/ai-briefing-home-assistant/assets/screenshots/example-1-light.png" width="480">

**Documentation:** [English](https://pixelspringer.github.io/ai-briefing-home-assistant/) · [Deutsch](https://pixelspringer.github.io/ai-briefing-home-assistant/de/)

## Features

- **One device per display or audience**, e.g. "Bedroom" for Joachim and Linda, "Linda" for her office.
- **Addressing:** choose who is addressed directly; everyone else is mentioned in the third person.
- **Any entities per person or shared:** calendars, weather, to-do lists and the state of any other entity.
- **Calendar lookahead** per calendar, e.g. 7 days for birthdays.
- **Schedule** from every 30 minutes to daily. If nothing changed since the last run, the AI is not called.
- **Fully editable global and device prompts:** the integration only supplies facts; tone and content live in the global prompt, formatting (Markdown heading, bold values and emojis) lives in the device prompt.
- **Action `ai_briefing.generate`** with both `text` (Markdown) and `plain_text` (ready for TTS and notifications).
- **Diagnostics:** inspect the data block and the full prompt without calling the AI.

## Requirements

- Home Assistant **2026.3** or newer.
- An [AI Task](https://www.home-assistant.io/integrations/ai_task/) entity, e.g. from OpenAI, Google Gemini, Anthropic or Ollama. Either choose it in AI Briefing or set it as the default for data generation in the AI suggestions settings of Home Assistant.

## Installation

### HACS (recommended)

[![Open your Home Assistant instance and open this repository in HACS.](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=pixelspringer&repository=ai-briefing-home-assistant&category=integration)

Or add `https://github.com/pixelspringer/ai-briefing-home-assistant` as a custom repository of type "Integration" in HACS. Then download "AI Briefing" and restart Home Assistant.

### Manual

Copy `custom_components/ai_briefing` from the [latest release](https://github.com/pixelspringer/ai-briefing-home-assistant/releases) to `config/custom_components/ai_briefing` and restart Home Assistant.

## Quick start

1. Add the integration:

   [![Open your Home Assistant instance and start setting up AI Briefing.](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=ai_briefing)

   or *Settings → Devices & services → Add integration → AI Briefing*. Choose an AI Task entity or leave the field empty to use the Home Assistant default.
2. On the integration page, select **Add briefing**: name, persons, who is addressed, entities, length and schedule.
3. Show it in a Markdown card:

   ```yaml
   type: markdown
   content: "{{ state_attr('sensor.ai_briefing_bedroom', 'markdown') }}"
   ```

4. Or generate it on demand, e.g. for TTS:

   ```yaml
   action: ai_briefing.generate
   target:
     entity_id: sensor.ai_briefing_bedroom
   response_variable: briefing
   ```

   The Markdown text is in `briefing.text`, and a stripped version without Markdown or emojis for speakers and notifications is in `briefing.plain_text`. More cards and automations are in [`examples/`](https://github.com/pixelspringer/ai-briefing-home-assistant/tree/main/examples) and in the [documentation](https://pixelspringer.github.io/ai-briefing-home-assistant/examples/).

## Privacy and costs

- **Your data goes to your AI provider.** Each run sends the names of the selected persons, appointment titles, times and locations, weather, to-do items and the states of the selected entities to the AI Task entity. With a cloud provider this data leaves your network; with a local model (e.g. Ollama) it stays at home. Downloaded diagnostics redact appointments, prompts and texts. Details: [Privacy and costs](https://pixelspringer.github.io/ai-briefing-home-assistant/privacy/).
- **Each generated briefing is one AI call** (two if the answer was too long). Scheduled runs skip the call when the data, the part of the day, the prompt and the AI Task entity are unchanged, so the interval is an upper limit, not the actual number of calls.

## Limitations

One AI Briefing entry per Home Assistant (with any number of briefings), data block and default prompt in English and German only, no update between scheduled runs, state limited to 255 characters (the full text is in the `markdown` attribute). See [Limitations and languages](https://pixelspringer.github.io/ai-briefing-home-assistant/limitations/).

## Documentation

| Page | Content |
| --- | --- |
| [Installation and removal](https://pixelspringer.github.io/ai-briefing-home-assistant/installation/) | HACS, manual, removing the integration |
| [Setup](https://pixelspringer.github.io/ai-briefing-home-assistant/setup/) | main entry, the five briefing steps, schedule |
| [Prompt](https://pixelspringer.github.io/ai-briefing-home-assistant/prompt/) | global and device prompt, default prompts, data block |
| [Entities and actions](https://pixelspringer.github.io/ai-briefing-home-assistant/entities/) | entity IDs, attributes, `ai_briefing.generate` |
| [Examples and use cases](https://pixelspringer.github.io/ai-briefing-home-assistant/examples/) | wall display, TTS after the alarm, push notification |
| [Privacy and costs](https://pixelspringer.github.io/ai-briefing-home-assistant/privacy/) | data flow, local models, tokens |
| [Troubleshooting](https://pixelspringer.github.io/ai-briefing-home-assistant/troubleshooting/) | repairs, debug log, diagnostics, common errors |
| [Limitations and languages](https://pixelspringer.github.io/ai-briefing-home-assistant/limitations/) | known limitations, supported languages |

## Support and contributing

- Questions and bug reports: [SUPPORT.md](https://github.com/pixelspringer/ai-briefing-home-assistant/blob/main/SUPPORT.md) and the [issue forms](https://github.com/pixelspringer/ai-briefing-home-assistant/issues/new/choose).
- Security vulnerabilities: [SECURITY.md](https://github.com/pixelspringer/ai-briefing-home-assistant/blob/main/SECURITY.md).
- Code, documentation and translations: [CONTRIBUTING.md](https://github.com/pixelspringer/ai-briefing-home-assistant/blob/main/CONTRIBUTING.md). Everyone taking part agrees to the [Code of Conduct](https://github.com/pixelspringer/ai-briefing-home-assistant/blob/main/CODE_OF_CONDUCT.md).
- Release notes: [GitHub Releases](https://github.com/pixelspringer/ai-briefing-home-assistant/releases).

## License

[MIT](https://github.com/pixelspringer/ai-briefing-home-assistant/blob/main/LICENSE)
