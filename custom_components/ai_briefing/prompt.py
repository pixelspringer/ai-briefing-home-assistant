"""Prompt engine for the AI Briefing integration.

This module is intentionally free of Home Assistant imports so it can be
unit tested in isolation. It renders the collected payload as a plain data
block (facts only, no instructions), joins it with the user editable prompts
and post-processes the answer.
"""

from __future__ import annotations

from datetime import date, datetime, timedelta
import hashlib
import re
from typing import Any

WEEKDAYS_DE = [
    "Montag",
    "Dienstag",
    "Mittwoch",
    "Donnerstag",
    "Freitag",
    "Samstag",
    "Sonntag",
]
WEEKDAYS_EN = [
    "Monday",
    "Tuesday",
    "Wednesday",
    "Thursday",
    "Friday",
    "Saturday",
    "Sunday",
]

DAYPARTS_DE = {
    "morning": "morgens",
    "midday": "mittags",
    "evening": "abends",
    "night": "nachts",
}

CONDITIONS_DE = {
    "clear-night": "klar",
    "cloudy": "bewölkt",
    "exceptional": "Unwetter",
    "fog": "Nebel",
    "hail": "Hagel",
    "lightning": "Gewitter",
    "lightning-rainy": "Gewitter mit Regen",
    "partlycloudy": "teilweise bewölkt",
    "pouring": "Starkregen",
    "rainy": "Regen",
    "snowy": "Schnee",
    "snowy-rainy": "Schneeregen",
    "sunny": "sonnig",
    "windy": "windig",
    "windy-variant": "windig und bewölkt",
}

CONDITIONS_EN = {
    "clear-night": "clear",
    "cloudy": "cloudy",
    "exceptional": "severe weather",
    "fog": "fog",
    "hail": "hail",
    "lightning": "thunderstorm",
    "lightning-rainy": "thunderstorm with rain",
    "partlycloudy": "partly cloudy",
    "pouring": "heavy rain",
    "rainy": "rain",
    "snowy": "snow",
    "snowy-rainy": "sleet",
    "sunny": "sunny",
    "windy": "windy",
    "windy-variant": "windy and cloudy",
}

STATES_DE = {"unavailable": "nicht verfügbar", "unknown": "unbekannt"}


def is_german(language: str | None) -> bool:
    """Return True if the language code is German; anything else is English."""
    return (language or "").lower().startswith("de")


def translate_condition(condition: str | None, language: str | None) -> str | None:
    """Translate a HA weather condition code for the prompt."""
    if condition is None:
        return None
    if is_german(language):
        return CONDITIONS_DE.get(condition, condition)
    return CONDITIONS_EN.get(condition, condition.replace("-", " "))


def _fmt_dt(value: str | None, *, all_day: bool, now: datetime, german: bool) -> str:
    """Format an ISO date/datetime relative to now for the prompt."""
    if not value:
        return ""
    try:
        if all_day or len(value) == 10:
            day = date.fromisoformat(value[:10])
            time_part = ""
        else:
            parsed = datetime.fromisoformat(value)
            if parsed.tzinfo is not None and now.tzinfo is not None:
                parsed = parsed.astimezone(now.tzinfo)
            day = parsed.date()
            time_part = parsed.strftime("%H:%M")
    except ValueError:
        return value

    delta = (day - now.date()).days
    if german:
        rel = {0: "heute", 1: "morgen", 2: "übermorgen"}.get(
            delta, f"{WEEKDAYS_DE[day.weekday()]} {day.strftime('%d.%m.')}"
        )
        if not time_part:
            return f"{rel} (ganztägig)"
        return f"{rel} {time_part} Uhr"
    rel = {0: "today", 1: "tomorrow"}.get(
        delta, f"{WEEKDAYS_EN[day.weekday()]} {day.isoformat()}"
    )
    if not time_part:
        return f"{rel} (all day)"
    return f"{rel} {time_part}"


def _fmt_day(value: str | None, now: datetime, german: bool) -> str:
    when = _fmt_dt(value, all_day=True, now=now, german=german)
    return when.replace(" (ganztägig)", "").replace(" (all day)", "")


def _as_local(value: str, now: datetime) -> datetime:
    parsed = datetime.fromisoformat(value)
    if parsed.tzinfo is None or now.tzinfo is None:
        return parsed.replace(tzinfo=now.tzinfo)
    return parsed.astimezone(now.tzinfo)


def _fmt_event(event: dict[str, Any], now: datetime, german: bool) -> str:
    """Format when an event happens, with the end of multi-day and ongoing ones.

    Events that started before today are shown as today plus their end, so a
    past start date is not mistaken for an upcoming appointment.
    """
    start = event.get("start")
    end = event.get("end")
    all_day = bool(event.get("all_day", False))
    when = _fmt_dt(start, all_day=all_day, now=now, german=german)
    if not start or not end:
        return when

    if all_day:
        try:
            first = max(date.fromisoformat(start[:10]), now.date())
            # The end date of an all-day event is exclusive
            last = date.fromisoformat(end[:10]) - timedelta(days=1)
        except ValueError:
            return when
        day = _fmt_day(first.isoformat(), now, german)
        if last <= first:
            return f"{day} (ganztägig)" if german else f"{day} (all day)"
        until = _fmt_day(last.isoformat(), now, german)
        if german:
            return f"{day} (ganztägig, bis {until})"
        return f"{day} (all day, until {until})"

    try:
        started = _as_local(start, now)
        ended = _as_local(end, now)
    except ValueError:
        return when
    if started.date() >= now.date() or ended <= now:
        return when
    until = _fmt_dt(end, all_day=False, now=now, german=german)
    if german:
        return f"heute (bis {until.removeprefix('heute ')})"
    return f"today (until {until.removeprefix('today ')})"


def _fmt_span(hours: int, german: bool) -> str:
    if hours >= 48 and hours % 24 == 0:
        days = hours // 24
        return f"nächste {days} Tage" if german else f"next {days} days"
    return f"nächste {hours} Std." if german else f"next {hours} h"


def _render_calendar(item: dict[str, Any], now: datetime, german: bool) -> list[str]:
    events = item.get("events") or []
    span = _fmt_span(int(item.get("lookahead_hours") or 0), german)
    if not events:
        empty = "keine Termine" if german else "no appointments"
        return [f"- {item['name']} ({span}): {empty}"]
    count = (
        f"{len(events)} Termin" + ("e" if len(events) != 1 else "")
        if german
        else f"{len(events)} appointment" + ("s" if len(events) != 1 else "")
    )
    lines = [f"- {item['name']} ({span}): {count}"]
    for event in events:
        when = _fmt_event(event, now, german)
        line = f"  - {when}: {event.get('summary') or '?'}"
        if event.get("location"):
            line += f" ({event['location']})"
        if event.get("also"):
            others = ", ".join(event["also"])
            line += f" (auch bei {others})" if german else f" (also {others})"
        lines.append(line)
    return lines


def _render_weather(item: dict[str, Any], now: datetime, german: bool) -> list[str]:
    unit = item.get("temperature_unit") or "°C"
    parts = []
    if item.get("current_condition"):
        current = f"{'aktuell' if german else 'now'} {item['current_condition']}"
        if item.get("current_temperature") is not None:
            current += f", {item['current_temperature']} {unit}"
        parts.append(current)
    window = item.get("window")
    if window:
        details = []
        if window.get("conditions"):
            details.append(", ".join(window["conditions"]))
        if window.get("temp_max") is not None:
            details.append(f"max {window['temp_max']} {unit}")
        if window.get("temp_min") is not None:
            details.append(f"min {window['temp_min']} {unit}")
        if window.get("precipitation_probability_max") is not None:
            prob = window["precipitation_probability_max"]
            details.append(
                f"Regenwahrscheinlichkeit bis {prob} %"
                if german
                else f"precipitation chance up to {prob} %"
            )
        if window.get("precipitation_total"):
            total = window["precipitation_total"]
            details.append(
                f"Niederschlag ca. {total} mm"
                if german
                else f"precipitation about {total} mm"
            )
        span = _fmt_span(int(item.get("window_hours") or 0), german)
        parts.append(f"{span}: " + ", ".join(details))
    if not parts:
        parts.append("keine Daten" if german else "no data")
    lines = [f"- {item['name']}: " + "; ".join(parts)]
    for day in item.get("days", []):
        details = [p for p in [day.get("condition")] if p]
        if day.get("temp_max") is not None:
            details.append(f"max {day['temp_max']} {unit}")
        if day.get("temp_min") is not None:
            details.append(f"min {day['temp_min']} {unit}")
        if day.get("precipitation_probability") is not None:
            prob = day["precipitation_probability"]
            details.append(
                f"Regenwahrscheinlichkeit {prob} %"
                if german
                else f"precipitation chance {prob} %"
            )
        lines.append(
            f"  - {_fmt_day(day.get('date'), now, german)}: " + ", ".join(details)
        )
    return lines


def _render_todo(item: dict[str, Any], now: datetime, german: bool) -> list[str]:
    entries = item.get("items") or []
    if not entries:
        return [
            f"- {item['name']}: "
            + ("keine offenen Einträge" if german else "nothing open")
        ]
    count = (
        f"{len(entries)} offene" + (" Einträge" if len(entries) != 1 else "r Eintrag")
        if german
        else f"{len(entries)} open item" + ("s" if len(entries) != 1 else "")
    )
    lines = [f"- {item['name']}: {count}"]
    for entry in entries:
        line = f"  - {entry.get('summary') or '?'}"
        if entry.get("due"):
            due = _fmt_dt(
                entry["due"], all_day=len(entry["due"]) == 10, now=now, german=german
            )
            due = due.replace(" (ganztägig)", "").replace(" (all day)", "")
            line += f" ({'fällig' if german else 'due'} {due})"
        lines.append(line)
    return lines


def _render_generic(item: dict[str, Any], german: bool) -> list[str]:
    state = str(item.get("state"))
    if german:
        state = STATES_DE.get(state, state)
    line = f"- {item['name']}: {state}"
    if item.get("unit"):
        line += f" {item['unit']}"
    attributes = item.get("attributes") or {}
    if attributes:
        line += " (" + ", ".join(f"{k}: {v}" for k, v in attributes.items()) + ")"
    return [line]


def _render_item(item: dict[str, Any], now: datetime, german: bool) -> list[str]:
    domain = item.get("domain")
    if domain == "calendar":
        return _render_calendar(item, now, german)
    if domain == "weather":
        return _render_weather(item, now, german)
    if domain == "todo":
        return _render_todo(item, now, german)
    return _render_generic(item, german)


def render_data_block(
    payload: dict[str, Any], language: str | None, *, with_clock: bool = True
) -> str:
    """Render the payload as compact, readable facts for the LLM.

    Without the clock the block only changes when the data, the date or the
    part of the day changes; that version is used to detect changes.
    """
    german = is_german(language)
    now = datetime.fromisoformat(payload["now"])
    daypart = payload.get("daypart") or ""
    lines: list[str] = []

    weekday = (WEEKDAYS_DE if german else WEEKDAYS_EN)[now.weekday()]
    if german:
        part = DAYPARTS_DE.get(daypart, daypart)
        clock = f", {now.strftime('%H:%M')} Uhr" if with_clock else ""
        lines.append(f"Jetzt: {weekday}, {now.strftime('%d.%m.%Y')}{clock} ({part})")
    else:
        clock = f", {now.strftime('%H:%M')}" if with_clock else ""
        lines.append(f"Now: {weekday}, {now.strftime('%Y-%m-%d')}{clock} ({daypart})")

    if payload.get("addressed"):
        label = "Angesprochen" if german else "Addressed"
        lines.append(f"{label}: {', '.join(payload['addressed'])}")
    if payload.get("others"):
        label = "Weitere Personen" if german else "Other people"
        lines.append(f"{label}: {', '.join(payload['others'])}")
    label = "Maximale Länge" if german else "Maximum length"
    unit = "Zeichen" if german else "characters"
    lines.append(f"{label}: {payload['max_chars']} {unit}")

    for group in payload.get("groups", []):
        items = group.get("items") or []
        if group.get("name") is None and not items:
            continue
        lines.append("")
        if group.get("name") is None:
            lines.append("Gemeinsam:" if german else "Shared:")
        else:
            lines.append(f"{group['name']}:")
        if not items:
            lines.append("- keine Daten" if german else "- no data")
        for item in items:
            lines.extend(_render_item(item, now, german))

    return "\n".join(lines)


def data_hash(
    payload: dict[str, Any],
    language: str | None,
    *,
    rules: str,
    entity_id: str | None,
) -> str:
    """Fingerprint of everything that shapes the answer, without the clock time.

    Covers the data block, the editable prompts (rules) and the AI Task
    entity, so a changed configuration triggers a new briefing.
    """
    block = render_data_block(payload, language, with_clock=False)
    source = f"{block}\x00{rules}\x00{entity_id or ''}"
    return hashlib.sha256(source.encode()).hexdigest()[:16]


def join_rules(global_prompt: str, extra_prompt: str | None) -> str:
    """Global prompt plus the optional extra prompt of a briefing."""
    parts = [global_prompt.strip()]
    if extra_prompt and extra_prompt.strip():
        parts.append(extra_prompt.strip())
    return "\n\n".join(parts)


def build_instructions(
    data_block: str,
    *,
    global_prompt: str,
    extra_prompt: str | None,
    language: str | None,
) -> str:
    """Join the editable prompts with the data block."""
    header = "Daten:" if is_german(language) else "Data:"
    return f"{join_rules(global_prompt, extra_prompt)}\n\n{header}\n{data_block}"


def build_shorten_instruction(
    prompt: str, text: str, max_chars: int, language: str | None
) -> str:
    """Single retry when the answer was too long.

    Repeats the full prompt so the editable rules (greeting, addressing,
    form) still apply, and only reports the length as feedback.
    """
    if is_german(language):
        feedback = (
            f"Deine bisherige Antwort:\n{text}\n\nSie hat {len(text)} Zeichen, "
            f"erlaubt sind höchstens {max_chars}. Schreib das Briefing neu und kürzer."
        )
    else:
        feedback = (
            f"Your previous answer:\n{text}\n\nIt has {len(text)} characters, the "
            f"maximum is {max_chars}. Write the briefing again, shorter."
        )
    return f"{prompt}\n\n{feedback}"


_QUOTE_PAIRS = [('"', '"'), ("„", "“"), ("“", "”"), ("'", "'"), ("«", "»"), ("»", "«")]
_PREFIX_RE = re.compile(r"^(briefing|antwort|answer)\s*:\s*", re.IGNORECASE)
_EMOJI_RE = re.compile(
    r"[\U0001F000-\U0001FAFF\u2300-\u23FF\u2600-\u27BF\u2B50\u2B55\uFE0E\uFE0F\u200D]+"
)
_HEADING_RE = re.compile(r"^#{1,6}\s+(.*)$")
_LINE_PREFIX_RE = re.compile(r"^(?:>\s*|[-*+]\s+)")
_LINK_RE = re.compile(r"\[([^\]]+)\]\([^)]*\)")
_INLINE_MD_RE = re.compile(r"(\*\*|__|~~|`)(.+?)\1|(?<!\w)_([^_]+)_(?!\w)|\*([^*]+)\*")


def _strip_inline_md(line: str) -> str:
    """Remove inline Markdown formatting and emojis from one line."""
    line = _EMOJI_RE.sub("", line)
    line = _LINK_RE.sub(r"\1", line)
    prev = None
    while prev != line:
        prev = line
        line = _INLINE_MD_RE.sub(
            lambda m: m.group(2) or m.group(3) or m.group(4) or "", line
        )
    line = re.sub(r"\s+([,.;:!?])", r"\1", line)
    return re.sub(r"\s+", " ", line).strip()


def to_plain_text(text: str | None) -> str:
    """Plain single-paragraph text without Markdown or emojis (for TTS / push)."""
    cleaned = clean_output(text)
    if not cleaned:
        return ""
    raw_lines = [line for line in cleaned.splitlines() if line.strip()]
    parts: list[str] = []
    for idx, raw in enumerate(raw_lines):
        heading = _HEADING_RE.match(raw)
        content = heading.group(1) if heading else _LINE_PREFIX_RE.sub("", raw)
        part = _strip_inline_md(content)
        if not part:
            continue
        if heading and idx < len(raw_lines) - 1 and part[-1] not in ".!?:;,":
            part += "."
        parts.append(part)
    return " ".join(parts)


def clean_output(text: str | None) -> str:
    """Normalise whitespace and strip wrapping quotes / code fences / labels."""
    if not text:
        return ""
    result = str(text).strip()
    if result.startswith("```"):
        result = re.sub(r"^```[a-zA-Z]*\s*", "", result)
        result = re.sub(r"\s*```$", "", result)
    result = _PREFIX_RE.sub("", result.strip())
    for start, end in _QUOTE_PAIRS:
        if len(result) >= 2 and result.startswith(start) and result.endswith(end):
            result = result[len(start) : -len(end)].strip()
            break
    # Keep line breaks: the output is Markdown (e.g. "# Heading" + text on
    # the next line). Only normalise spaces and collapse excess blank lines.
    result = result.replace("\r\n", "\n")
    result = re.sub(r"[ \t]+", " ", result)
    result = re.sub(r" *\n *", "\n", result)
    result = re.sub(r"\n{3,}", "\n\n", result)
    return result.strip()


def enforce_length(text: str, max_chars: int) -> tuple[str, bool]:
    """Hard-limit the text to max_chars, preferring sentence boundaries.

    Returns the (possibly shortened) text and whether it was truncated.
    """
    if len(text) <= max_chars:
        return text, False

    window = text[:max_chars]
    # Prefer the last full sentence that keeps at least half the budget.
    sentence_end = max(
        window.rfind(mark + sep) for mark in ".!?" for sep in (" ", "\n")
    )
    if window.endswith((".", "!", "?")):
        sentence_end = len(window) - 1
    if sentence_end >= max_chars // 2:
        return window[: sentence_end + 1].strip(), True

    cut = window[: max_chars - 1]
    space = cut.rfind(" ")
    if space >= max_chars // 2:
        cut = cut[:space]
    return cut.rstrip(" ,;:-") + "…", True
