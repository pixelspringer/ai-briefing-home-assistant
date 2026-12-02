"""Constants for the AI Briefing integration."""

from __future__ import annotations

from typing import Final

DOMAIN: Final = "ai_briefing"

# Subentry type: one briefing (device) per display / audience
SUBENTRY_BRIEFING: Final = "briefing"

# --- Main entry options -----------------------------------------------------
CONF_AI_TASK_ENTITY: Final = "ai_task_entity"
CONF_GLOBAL_PROMPT: Final = "global_prompt"

# --- Briefing (subentry) data -------------------------------------------------
CONF_NAME: Final = "name"
CONF_PERSONS: Final = "persons"  # list[person_entity_id]
CONF_ADDRESSED: Final = "addressed"  # list[person_entity_id], subset of persons
CONF_PERSON_ENTITIES: Final = "person_entities"  # dict[person_id, list[entity_id]]
CONF_SHARED_ENTITIES: Final = "shared_entities"  # list[entity_id]
CONF_CALENDAR_LOOKAHEAD: Final = "calendar_lookahead"  # dict[calendar_id, hours]
CONF_EXTRA_PROMPT: Final = "extra_prompt"
CONF_MAX_CHARS: Final = "max_chars"
CONF_WINDOW_HOURS: Final = "window_hours"
CONF_INTERVAL: Final = "interval"  # minutes as string, see INTERVALS
CONF_START_TIME: Final = "start_time"

DEFAULT_MAX_CHARS: Final = 200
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
Du bist ein freundlicher Assistent im Smart Home und schreibst ein kurzes Briefing für den Haushalt. Schreibe höflich, motivierend und direkt auf den Punkt, ohne Floskeln, ohne Emojis und ohne Aufzählungszeichen.

Anrede: Beginne mit einer Begrüßung passend zur Tageszeit. Sprich die Personen unter „Angesprochen“ direkt an, eine Person mit du, mehrere mit ihr. Erwähne alle weiteren Personen in der dritten Person mit Namen.

Inhalt: Nenne nur das Wichtigste aus den Daten, etwa Anzahl und wichtigste Termine, das Wetter in wenigen Worten und besondere Hinweise wie Geburtstage. Erfinde nichts, was nicht in den Daten steht. Lass leere Bereiche weg.

Zeitangaben: Nenne Termine immer mit Uhrzeit, zum Beispiel „um 10 Uhr“, nie relativ wie „in einer Stunde“.

Form: Halte die maximale Länge aus den Daten ein. Zwei bis vier kurze Sätze, keine Überschrift, keine Anführungszeichen. Leichtes Markdown wie **fett** für eine Uhrzeit ist erlaubt. Antworte ausschließlich mit dem Briefing-Text."""

DEFAULT_GLOBAL_PROMPT_EN: Final = """\
You are a friendly smart home assistant writing a short briefing for the household. Be polite, encouraging and to the point, without filler phrases, emojis or bullet points.

Addressing: Start with a greeting that fits the time of day. Address the people listed under "Addressed" directly as you. Mention everyone else in the third person by name.

Content: Mention only what matters in the data, such as the number and key appointments, the weather in a few words and special notes like birthdays. Never invent anything that is not in the data. Skip empty sections.

Times: Always state appointments with their clock time, e.g. "at 10 am", never relative like "in an hour".

Form: Stay within the maximum length given in the data. Two to four short sentences, no heading, no quotes. Light markdown like **bold** for a time is allowed. Reply only with the briefing text."""

# --- Service ------------------------------------------------------------------
SERVICE_GENERATE: Final = "generate"

# --- Entity attributes --------------------------------------------------------
ATTR_MARKDOWN: Final = "markdown"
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
