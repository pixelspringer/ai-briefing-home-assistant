# Support

## Documentation first

Most questions are answered in the [documentation](https://pixelspringer.com/ai-briefing-home-assistant/) ([Deutsch](https://pixelspringer.com/ai-briefing-home-assistant/de/)): installation, setup, prompt, entities, actions and examples. Start with [Troubleshooting](https://pixelspringer.com/ai-briefing-home-assistant/troubleshooting/) if something does not work, and check the [known limitations](https://pixelspringer.com/ai-briefing-home-assistant/limitations/) before requesting a feature.

## Where to ask

| Topic | Where |
| --- | --- |
| Question about using AI Briefing | [Issue: Question](https://github.com/pixelspringer/ai-briefing-home-assistant/issues/new?template=question.yml) |
| Something does not work as documented | [Issue: Bug report](https://github.com/pixelspringer/ai-briefing-home-assistant/issues/new?template=bug_report.yml) |
| Idea or new feature | [Issue: Feature request](https://github.com/pixelspringer/ai-briefing-home-assistant/issues/new?template=feature_request.yml) |
| Security vulnerability | Privately, see [SECURITY.md](SECURITY.md) |
| Home Assistant in general or a specific AI provider | [Home Assistant Community](https://community.home-assistant.io/) |

Please search [existing issues](https://github.com/pixelspringer/ai-briefing-home-assistant/issues?q=is%3Aissue) first and write in English so others can find the answer, too.

## What to include in a bug report

1. **Versions:** Home Assistant (*Settings → About*) and AI Briefing (*HACS* or `manifest.json`). Please update to the latest release first.
2. **AI Task provider and model**, e.g. OpenAI gpt-5-mini or Ollama with a local model.
3. **Diagnostics:** *Settings → Devices & services → AI Briefing*, open the briefing device, then *⋮ → Download diagnostics*. Personal text and display names are redacted, though entity IDs and device metadata remain visible—review the file before attaching it (see [SECURITY.md](SECURITY.md#sharing-diagnostics-and-logs)).
4. **Debug log:** enable debug logging, reproduce the problem (e.g. with the *Generate* button) and attach the relevant lines:

   ```yaml
   logger:
     logs:
       custom_components.ai_briefing: debug
   ```

   Alternatively use *Enable debug logging* on the integration page; disabling it downloads the log. Prompts and generated texts are not logged, but briefing names and entity IDs appear—review the excerpt before publishing (see [SECURITY.md](SECURITY.md#sharing-diagnostics-and-logs)).

5. **Steps to reproduce** and what you expected instead.

This is a volunteer project; responses may take a few days.
