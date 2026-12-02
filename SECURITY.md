# Security Policy

## Supported versions

Only the latest release of AI Briefing receives security fixes. Please update before reporting.

| Version | Supported |
| --- | --- |
| Latest release (currently 1.0.0) | Yes |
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

- Each run builds a data block from the configured persons and entities: names of persons, appointment titles, times and locations from calendars, weather, to-do items and the states and some attributes of any other selected entity. Together with the global and extra prompt it is passed to Home Assistant's AI Task.
- If that AI Task entity uses a cloud provider (e.g. OpenAI, Google Gemini, Anthropic), this data leaves your network and is processed under the provider's terms. With a local model (e.g. Ollama) it stays local.
- Only select entities whose data you are comfortable sharing with the provider. The prompt sensor and the *Check data block* button show exactly what would be sent, without calling the AI.

More details, including what is not sent: [Privacy and costs](https://pixelspringer.github.io/ai-briefing-home-assistant/privacy/).

## Sharing diagnostics and logs

- **Diagnostics** (*Download diagnostics* on the integration or a briefing device) redact appointment titles, locations, to-do items, the lists of addressed and other persons, prompts, the data block and generated texts. Entity IDs, display names of persons and entities in the raw data, briefing names, states of other entities, configuration structure, results, timings and errors remain visible; entity IDs such as `person.linda` or `calendar.linda_work` can contain names. Review the file before attaching it to an issue.
- **Debug logs** (`custom_components.ai_briefing: debug`) contain the **full, unredacted prompt** including all personal data. Remove personal content before sharing log excerpts publicly.
- The attributes of the prompt sensor are not redacted either; do not paste them unreviewed.
