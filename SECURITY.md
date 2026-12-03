# Security Policy

## Supported versions

Only the latest release of AI Briefing receives security fixes. Please update before reporting.

| Version | Supported |
| --- | --- |
| Latest release | Yes |
| Older releases | No |

AI Briefing requires Home Assistant 2026.3.0 or newer. Vulnerabilities in Home Assistant itself or in an AI Task integration belong to the [Home Assistant project](https://www.home-assistant.io/security/) or the respective integration.

## Reporting a vulnerability

Please do **not** open a public issue for security problems.

Report them privately via [GitHub Private Vulnerability Reporting](https://github.com/pixelspringer/ai-briefing-home-assistant/security/advisories/new) (*Security → Report a vulnerability*). Include:

- the affected version and Home Assistant version,
- a description of the problem and its impact,
- steps to reproduce or a proof of concept.

This is a volunteer project. You can expect an acknowledgement within a week. Once a fix is released, the advisory will be published and you will be credited unless you prefer otherwise.

## Data flow and privacy

AI Briefing itself does not contact any external service. It does, however, send data to the AI Task entity you choose:

- Each run builds a data block from the configured persons and entities: names of persons, appointment titles, times and locations from calendars, weather, to-do items and the states and some attributes of any other selected entity. Together with the global and device prompt it is passed to Home Assistant's AI Task.
- If that AI Task entity uses a cloud provider (e.g. OpenAI, Google Gemini, Anthropic), this data leaves your network and is processed under the provider's terms. With a local model (e.g. Ollama) it stays local.
- Only select entities whose data you are comfortable sharing with the provider. The prompt sensor and the *Check data block* button show exactly what would be sent, without calling the AI.

More details, including what is not sent: [Privacy and costs](https://pixelspringer.com/ai-briefing-home-assistant/privacy/).

## Sharing diagnostics and logs

Because a personal briefing only works when plenty of personal household data flows into it, AI Briefing redacts diagnostics and restricts debug log output more strictly than typical integrations:

- **Diagnostics** (*Download diagnostics* on the integration or a briefing device) redact briefing, person and entity display names (`name`), the lists of addressed and other persons, appointment titles, locations, shared-appointment notes, to-do items, free-text states and string attributes of other entities, custom prompts, the data block and generated texts. Technical structure and metadata remain visible: entity IDs (such as `person.linda` or `calendar.linda_work`), prompt modes (`default` / `custom` / `none`), numeric values, `device_class`, standard Home Assistant states (such as `on`, `off`, `home`, `open` or `locked`), weather values, results, timings, token counts and errors. Because entity IDs and Home Assistant's outer device metadata can still contain names, review the file before attaching it to a public issue.
- **Debug logs** (`custom_components.ai_briefing: debug`) omit the prompt, appointments and generated texts, logging only run metadata (timestamps, the AI Task entity used, character counts, data hash, shortening retries and errors) alongside briefing names and entity IDs. Review log excerpts before posting them publicly.
- **Prompt sensor attributes** are intentionally unredacted so you can inspect the exact data block and prompt locally in Home Assistant; do not paste them unreviewed into public issues.
