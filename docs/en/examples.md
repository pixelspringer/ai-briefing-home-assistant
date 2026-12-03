# Examples and use cases

All examples come from the [`examples/`](https://github.com/pixelspringer/ai-briefing-home-assistant/tree/main/examples) folder. Every card below is loaded into a real Home Assistant and photographed automatically, every automation is loaded and checked, so code and picture always match.

## Use cases

The same briefing can be used anywhere—as a card on a dashboard, without any dashboard at all over a speaker, or as a notification:

| Use case | How |
| --- | --- |
| **Dashboard** on a phone, tablet or wall display | A Markdown card with the `markdown` attribute, see [Dashboard](#dashboard). An interval of 30 or 60 minutes keeps it current; unchanged data does not call the AI. |
| **Voice output (TTS)** on a speaker | An automation calls `ai_briefing.generate` (or reads `plain_text` directly) and passes the text to `tts.speak`, e.g. in the morning or after an alarm—see [Read aloud](#read-aloud). |
| **Push notification** to a phone | An automation sends `plain_text` with the Companion app, see [Push notification](#push-notification). |

## Dashboard

### Briefing with the time it was generated

![Briefing with time](assets/screenshots/example-1-light.png#only-light){ width="480" }
![Briefing with time](assets/screenshots/example-1-dark.png#only-dark){ width="480" }

```yaml
--8<-- "examples/dashboard.yaml:briefing"
```

### Briefing plus a button to generate it again

![Briefing with button](assets/screenshots/example-2-light.png#only-light){ width="480" }
![Briefing with button](assets/screenshots/example-2-dark.png#only-dark){ width="480" }

```yaml
--8<-- "examples/dashboard.yaml:button"
```

### Plain text without a card frame

A greeting at the top of a wall display:

![Plain text](assets/screenshots/example-3-light.png#only-light){ width="480" }
![Plain text](assets/screenshots/example-3-dark.png#only-dark){ width="480" }

```yaml
--8<-- "examples/dashboard.yaml:text-only"
```

With `text_only: true` the card hides its frame and background, placing the heading and body text directly on the dashboard.

### Diagnostics: data block and prompt

![Diagnostics](assets/screenshots/example-4-light.png#only-light){ width="480" }
![Diagnostics](assets/screenshots/example-4-dark.png#only-dark){ width="480" }

```yaml
--8<-- "examples/dashboard.yaml:diagnostics"
```

## Automations

### Read aloud

Generate the briefing every weekday morning and read it out loud:

```yaml
--8<-- "examples/automations.yaml:morning"
```

Or five minutes after the alarm of a phone with the Home Assistant Companion app (Android provides the next alarm sensor):

```yaml
--8<-- "examples/automations.yaml:alarm"
```

Both use `briefing.plain_text` so heading hashes, bold asterisks and emojis are not read out loud. Generating on demand always calls the AI; to save calls, read the existing text with `state_attr('sensor.ai_briefing_bedroom', 'plain_text')` instead.

### Push notification

Send each new text to a phone:

```yaml
--8<-- "examples/automations.yaml:push"
```
