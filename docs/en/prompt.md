# Prompt

The prompt sent to the AI consists of three parts:

| Part | Content | Editable |
| --- | --- | --- |
| Global prompt | tone and all rules; prefilled with a default text | yes, in the main entry |
| Extra prompt | additions for one briefing, e.g. "No work appointments on weekends" | yes, per briefing |
| Data block | facts only | no |

During setup the field "Global prompt" is prefilled with a default text in the system language (German for a German system language, English otherwise) and saved with it. If you clear the field, AI Briefing uses the default text of the current system language again. The data block always follows the system language. To get briefings in another language, write that into the global prompt, e.g. "Always answer in French"; the data block stays in English or German (see [Limitations and languages](limitations.md#supported-languages)).

Everything in the prompt is sent to the AI provider, see [Privacy and costs](privacy.md).

## Data block

The data block of the "Bedroom" briefing from the screenshots:

```text
Now: Tuesday, 2026-12-01, 07:08 (morning)
Addressed: Linda, Joachim
Maximum length: 200 characters

Linda:
- Linda's work (next 12 h): 2 appointments
  - today 09:00: Team meeting
  - today 14:00: Customer meeting
- Linda's phone battery: 45 % (device_class: battery)

Joachim:
- Joachim's work (next 12 h): 1 appointment
  - today 10:00: Dentist

Shared:
- Home: now sunny, 8 °C; next 12 h: sunny, max 14 °C, min 9 °C, precipitation chance up to 0 %
  - today: sunny, max 14 °C, min 6 °C, precipitation chance 0 %
- Birthdays (next 7 days): 1 appointment
  - Saturday 2026-12-05 (all day): Grandma (80)
- Bedroom window: off (device_class: window)
```

If the same appointment is in several personal calendars, the data block notes that ("also Joachim").

## Too long answers

The prompt tells the AI the maximum length. If the AI ignores it, the integration shortens the answer. First the AI gets the full prompt once more plus a note on how long its answer was, so greeting, addressing and form are kept. If that is still too long, the text is cut at the end of a sentence and the attribute `truncated` is `true`. Quotes or code blocks around the answer are removed.

The shortening request is a second AI call, at most one per run. If it happens often, ask for shorter answers in the prompt or raise the maximum length of the briefing.

## Limits of the data block

To keep the prompt short, the data block contains per entity at most:

| Entity | Content |
| --- | --- |
| Calendar | the next 8 appointments within the lookahead: time, title, location |
| Weather | current condition and temperature, hourly forecast summarised over the time window, daily forecast for up to 3 days within the time window |
| To-do list | up to 10 open items; due dates within the time window |
| Any other entity | state, unit and up to 6 short attributes (no IDs, coordinates or texts over 60 characters) |

## Debug log

The debug log also shows the full prompt:

```yaml
logger:
  logs:
    custom_components.ai_briefing: debug
```
