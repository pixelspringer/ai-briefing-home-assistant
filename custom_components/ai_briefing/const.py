"""Constants for the AI Briefing integration."""

from __future__ import annotations

from typing import Final

DOMAIN: Final = "ai_briefing"

# Subentry type: one briefing (device) per person or group of people
SUBENTRY_BRIEFING: Final = "briefing"

# --- Main entry options -----------------------------------------------------
CONF_AI_TASK_ENTITY: Final = "ai_task_entity"
CONF_GLOBAL_PROMPT_MODE: Final = "global_prompt_mode"
CONF_GLOBAL_PROMPT: Final = "global_prompt"

# --- Briefing (subentry) data -------------------------------------------------
CONF_NAME: Final = "name"
CONF_PERSONS: Final = "persons"  # list[person_entity_id]
CONF_ADDRESSED: Final = "addressed"  # list[person_entity_id], subset of persons
CONF_PERSON_ENTITIES: Final = "person_entities"  # dict[person_id, list[entity_id]]
CONF_SHARED_ENTITIES: Final = "shared_entities"  # list[entity_id]
CONF_CALENDAR_LOOKAHEAD: Final = "calendar_lookahead"  # dict[calendar_id, hours]
CONF_EXTRA_PROMPT_MODE: Final = "extra_prompt_mode"
CONF_EXTRA_PROMPT: Final = "extra_prompt"
CONF_MAX_CHARS: Final = "max_chars"
CONF_WINDOW_HOURS: Final = "window_hours"
CONF_INTERVAL: Final = "interval"  # minutes as string, see INTERVALS
CONF_START_TIME: Final = "start_time"

PROMPT_MODE_DEFAULT: Final = "default"
PROMPT_MODE_CUSTOM: Final = "custom"
PROMPT_MODE_NONE: Final = "none"
GLOBAL_PROMPT_MODES: Final = [PROMPT_MODE_DEFAULT, PROMPT_MODE_CUSTOM]
EXTRA_PROMPT_MODES: Final = [PROMPT_MODE_DEFAULT, PROMPT_MODE_CUSTOM, PROMPT_MODE_NONE]

DOCS_PROMPT_URL_EN: Final = (
    "https://pixelspringer.github.io/ai-briefing-home-assistant/prompt/"
)
DOCS_PROMPT_URL_DE: Final = (
    "https://pixelspringer.github.io/ai-briefing-home-assistant/de/prompt/"
)

DEFAULT_MAX_CHARS: Final = 300
MIN_MAX_CHARS: Final = 60
MAX_MAX_CHARS: Final = 500  # full text lives in the markdown attribute
DEFAULT_WINDOW_HOURS: Final = 12
DEFAULT_INTERVAL: Final = "60"
DEFAULT_START_TIME: Final = "05:00:00"

# Upper limit for one AI Task call, so a hanging provider cannot block a briefing
AI_TASK_TIMEOUT: Final = 120

# Every interval divides 24 h evenly, so the daily schedule repeats itself.
INTERVALS: Final = ["30", "60", "120", "240", "360", "720", "1440"]

# The state holds at most 255 characters, so it shows a short preview
STATE_PREVIEW_LENGTH: Final = 250

# Parts of the day (start hour). A new part of the day counts as a change,
# so the greeting is refreshed even when the data stays the same.
DAYPARTS: Final = (
    (5, "morning"),
    (11, "midday"),
    (17, "evening"),
    (22, "night"),
)

DEFAULT_GLOBAL_PROMPT_DE: Final = """\
# Rolle
Du bist ein freundlicher Assistent im Smart Home und schreibst ein kurzes Briefing für den Haushalt. Schreibe höflich, motivierend und direkt auf den Punkt, ohne Floskeln und ohne Aufzählungszeichen.

# Anrede und Begrüßung
Sprich die Personen unter „Angesprochen“ direkt an: eine Person mit „du“, mehrere mit „ihr“. Erwähne alle unter „Weitere Personen“ in der dritten Person mit Namen.

Beginne mit einer kurzen, lockeren Begrüßung mit den Namen aus „Angesprochen“, passend zur Tageszeit in Klammern bei „Jetzt“:

- morgens:
  - Guten Morgen, Linda
- mittags / nachts:
  - Hey Linda
  - Hallo Linda
  - Hi Linda
  **Niemals „Guten Mittag“, „Guten Nachmittag“ oder „Gute Nacht“.**
- abends:
  - Guten Abend, Linda
  - Schönen Abend, Linda

Die Namen sind nur Beispiele. Setze die tatsächlichen Namen aus „Angesprochen“ ein (stehen dort keine, begrüße ohne Namen). Wähle zufällig eine Variante des passenden Zeitfensters, bleib aber ausschließlich bei diesen Formulierungen.

# Inhalt und Kürze
Nenne nur das Wichtigste aus den Daten, etwa Anzahl und wichtigste Termine, das Wetter in wenigen Worten und besondere Hinweise wie Geburtstage oder auffällige Zustände. **Erfinde nichts, was nicht in den Daten steht.** Lass leere Bereiche weg.

Nenne Termine immer mit fester Uhrzeit, nie relativ wie „in einer Stunde“. Stelle Uhrzeiten, wenn die Minuten 00 sind, ohne Minuten dar (z. B. „10 Uhr“ statt „10:00 Uhr“) und Zahlenwerte nie mit Nachkommastelle. Halte die maximale Länge aus den Daten ein und antworte ausschließlich mit dem Briefing."""

DEFAULT_GLOBAL_PROMPT_EN: Final = """\
# Role
You are a friendly smart home assistant writing a short briefing for the household. Be polite, encouraging and straight to the point, without filler phrases or bullet points.

# Addressing and greeting
Address the people listed under "Addressed" directly as "you". Mention everyone under "Other people" in the third person by name.

Start with a short, casual greeting using the names from "Addressed", matching the time of day in parentheses at "Now":

- morning:
  - Good morning, Linda
- midday / night:
  - Hey Linda
  - Hello Linda
  - Hi Linda
  **Never "Good midday" or "Good night".**
- evening:
  - Good evening, Linda
  - Have a nice evening, Linda

The names are only examples. Insert the actual names from "Addressed" (if none are listed, greet without names). Pick one variant of the matching time slot at random, and stick strictly to these phrasings.

# Content and brevity
Mention only what matters in the data, such as the number and key appointments, the weather in a few words and special notes like birthdays or notable states. **Never invent anything that is not in the data.** Skip empty sections.

Always state appointments with a fixed clock time, never relative like "in an hour". Omit `:00` on full hours (e.g. "10 am" instead of "10:00 am") and never show decimal places on numbers. Stay within the maximum length given in the data and reply exclusively with the briefing."""

DEFAULT_EXTRA_PROMPT_DE: Final = """\
# Darstellung
Antworte in Markdown. Setze die Begrüßung als Überschrift mit genau einer Raute (`# ...`). Schreibe darunter zwei bis vier kurze Sätze als Fließtext, ohne weitere Überschriften, ohne Aufzählungszeichen und ohne Anführungszeichen. Schreibe wichtige Werte und markante Informationen (wie Uhrzeiten und Temperaturen) fett, zum Beispiel **10 Uhr**, **17:30 Uhr** oder **bewölkt bei 6 °C**. Die Überschrift zählt bei der maximalen Länge mit.

# Emojis
Emojis sind verboten, mit genau zwei Ausnahmen:

1. **Ende der Überschrift:** genau ein zufälliges Emoji passend zur Tageszeit bei „Jetzt“:
   - morgens: ☀️ 🌞 🐓 🥐
   - mittags: ☀️ 🌤️ 👋 🙌 🌻
   - abends: 🌇 🌆 🌙 🛋️ ✨
   - nachts: 🌙 🌛 🌌 ⭐ 😴 🦉

2. **Direkt hinter der Wetterangabe** (z. B. **bewölkt bei 6 °C** ☁️): genau ein Emoji passend zum Wetterzustand:
   - sonnig: ☀️ | klar (nachts): 🌙
   - teilweise bewölkt: 🌤️ | bewölkt: ☁️
   - Regen, Starkregen: 🌧️
   - Gewitter, Gewitter mit Regen, Unwetter: ⛈️
   - Schnee, Schneeregen, Hagel: ❄️
   - Nebel: 🌫️ | windig, windig und bewölkt: 💨
   (Ohne Wetterzustand in den Daten kein Emoji.)"""

DEFAULT_EXTRA_PROMPT_EN: Final = """\
# Formatting
Reply in Markdown. Put the greeting in a level-1 heading (`# ...`). Below it, write two to four short sentences as running prose, without further headings, bullet points or quotation marks. Write key values and salient facts (such as times and temperatures) in bold, for example **10 am**, **5:30 pm** or **cloudy at 6 °C**. The heading counts towards the maximum length.

# Emojis
Emojis are forbidden, with exactly two exceptions:

1. **End of the heading:** exactly one random emoji matching the time of day at "Now":
   - morning: ☀️ 🌞 🐓 🥐
   - midday: ☀️ 🌤️ 👋 🙌 🌻
   - evening: 🌇 🌆 🌙 🛋️ ✨
   - night: 🌙 🌛 🌌 ⭐ 😴 🦉

2. **Directly after the weather phrase** (e.g. **cloudy at 6 °C** ☁️): exactly one emoji matching the weather condition:
   - sunny: ☀️ | clear (at night): 🌙
   - partly cloudy: 🌤️ | cloudy: ☁️
   - rain, heavy rain: 🌧️
   - thunderstorm, thunderstorm with rain, severe weather: ⛈️
   - snow, sleet, hail: ❄️
   - fog: 🌫️ | windy, windy and cloudy: 💨
   (No emoji if there is no weather condition in the data.)"""

# --- Service ------------------------------------------------------------------
SERVICE_GENERATE: Final = "generate"

# --- Entity attributes --------------------------------------------------------
ATTR_MARKDOWN: Final = "markdown"
ATTR_PLAIN_TEXT: Final = "plain_text"
ATTR_GENERATED_AT: Final = "generated_at"
ATTR_CHAR_COUNT: Final = "char_count"
ATTR_TRUNCATED: Final = "truncated"
ATTR_TOKEN_USAGE: Final = "token_usage"  # noqa: S105  # attribute name, not a secret
ATTR_LAST_ERROR: Final = "last_error"
ATTR_ADDRESSED: Final = "addressed"
ATTR_DATA_HASH: Final = "data_hash"
ATTR_RESULT: Final = "result"
ATTR_DURATION: Final = "duration_seconds"
ATTR_DATA_BLOCK: Final = "data_block"
ATTR_PROMPT: Final = "prompt"
ATTR_RAW_RESPONSE: Final = "raw_response"
ATTR_SHORTENED_RESPONSE: Final = "shortened_response"
ATTR_RAW_PAYLOAD: Final = "raw_payload"

# Results of a run (sensor "Letzter Lauf")
RESULT_GENERATED: Final = "generated"
RESULT_SKIPPED: Final = "skipped"
RESULT_PREVIEW: Final = "preview"
RESULT_ERROR: Final = "error"

SIGNAL_UPDATED: Final = f"{DOMAIN}_updated_{{entry_id}}"

# Repair issues while no usable AI Task entity exists
ISSUE_AI_TASK_UNAVAILABLE: Final = "ai_task_unavailable"
ISSUE_AI_TASK_NOT_SET: Final = "ai_task_not_set"
