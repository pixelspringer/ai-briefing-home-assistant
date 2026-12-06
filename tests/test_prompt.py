"""Tests for the pure prompt helpers."""

from custom_components.ai_briefing.prompt import (
    CONDITIONS_DE,
    CONDITIONS_EN,
    build_instructions,
    clean_output,
    data_hash,
    enforce_length,
    render_data_block,
    to_plain_text,
    translate_condition,
)

PAYLOAD = {
    "now": "2026-10-26T07:00:00+01:00",
    "daypart": "morning",
    "window_hours": 12,
    "max_chars": 200,
    "addressed": ["Joachim"],
    "others": ["Linda"],
    "groups": [
        {
            "person": "person.joachim",
            "name": "Joachim",
            "items": [
                {
                    "domain": "calendar",
                    "name": "Kalender Arbeit",
                    "lookahead_hours": 12,
                    "events": [
                        {
                            "summary": "Teammeeting",
                            "start": "2026-10-26T09:00:00+01:00",
                            "all_day": False,
                        }
                    ],
                },
                {
                    "domain": "sensor",
                    "name": "Handy-Akku",
                    "state": 45,
                    "unit": "%",
                    "attributes": {"device_class": "battery"},
                },
            ],
        },
        {"person": "person.linda", "name": "Linda", "items": []},
        {
            "person": None,
            "name": None,
            "items": [
                {
                    "domain": "calendar",
                    "name": "Geburtstage",
                    "lookahead_hours": 168,
                    "events": [
                        {"summary": "Oma (80)", "start": "2026-10-27", "all_day": True}
                    ],
                },
                {
                    "domain": "weather",
                    "name": "Wetter",
                    "window_hours": 12,
                    "current_condition": "sonnig",
                    "current_temperature": 8,
                    "temperature_unit": "°C",
                    "window": {"temp_max": 14, "temp_min": 8, "conditions": ["sonnig"]},
                },
                {
                    "domain": "todo",
                    "name": "Einkaufsliste",
                    "items": [{"summary": "Milch", "due": "2026-10-26"}],
                },
                {
                    "domain": "binary_sensor",
                    "name": "Fenster Bad",
                    "state": "unavailable",
                },
            ],
        },
    ],
}


def test_render_data_block_german() -> None:
    text = render_data_block(PAYLOAD, "de")
    lines = text.splitlines()
    assert lines[:4] == [
        "Jetzt: Montag, 26.10.2026, 07:00 Uhr (morgens)",
        "Angesprochen: Joachim",
        "Weitere Personen: Linda",
        "Maximale Länge: 200 Zeichen",
    ]
    assert "Joachim:" in lines
    assert "- Kalender Arbeit (nächste 12 Std.): 1 Termin" in lines
    assert "  - heute 09:00 Uhr: Teammeeting" in lines
    assert "- Handy-Akku: 45 % (device_class: battery)" in lines
    assert "Linda:\n- keine Daten" in text
    assert "Gemeinsam:" in lines
    assert "- Geburtstage (nächste 7 Tage): 1 Termin" in lines
    assert "  - morgen (ganztägig): Oma (80)" in lines
    assert (
        "- Wetter: aktuell sonnig, 8 °C; nächste 12 Std.: sonnig, max 14 °C, min 8 °C"
        in lines
    )
    assert "- Einkaufsliste: 1 offener Eintrag" in lines
    assert "  - Milch (fällig heute)" in lines
    assert "- Fenster Bad: nicht verfügbar" in lines


def test_render_data_block_english() -> None:
    text = render_data_block(PAYLOAD, "en")
    assert render_data_block(PAYLOAD, None) == text
    assert text.startswith("Now: Monday, 2026-10-26, 07:00 (morning)")
    assert "Addressed: Joachim" in text
    assert "Shared:" in text
    assert "  - today 09:00: Teammeeting" in text
    assert "- Geburtstage (next 7 days): 1 appointment" in text


def _calendar_block(events: list[dict], language: str) -> list[str]:
    payload = {
        "now": "2026-10-26T07:00:00+01:00",
        "daypart": "morning",
        "max_chars": 200,
        "groups": [
            {
                "name": None,
                "items": [
                    {
                        "domain": "calendar",
                        "name": "Familie",
                        "lookahead_hours": 168,
                        "events": events,
                    }
                ],
            }
        ],
    }
    return render_data_block(payload, language).splitlines()[-len(events) :]


CALENDAR_EVENTS = [
    {"summary": "Urlaub", "start": "2026-10-20", "end": "2026-11-01", "all_day": True},
    {"summary": "Messe", "start": "2026-10-25", "end": "2026-10-27", "all_day": True},
    {
        "summary": "Nachtdienst",
        "start": "2026-10-25T22:00:00+01:00",
        "end": "2026-10-26T09:00:00+01:00",
        "all_day": False,
    },
    {
        "summary": "Rufbereitschaft",
        "start": "2026-10-25T10:00:00+01:00",
        "end": "2026-10-27T10:00:00+01:00",
        "all_day": False,
    },
    {"summary": "Kurs", "start": "2026-10-28", "end": "2026-10-31", "all_day": True},
    {
        "summary": "Kaputt",
        "start": "2026-10-29",
        "end": "unbekannt",
        "all_day": True,
    },
    {
        "summary": "Defekt",
        "start": "2026-10-29T10:00:00+01:00",
        "end": "unbekannt",
        "all_day": False,
    },
]


def test_render_ongoing_and_multi_day_events_german() -> None:
    assert _calendar_block(CALENDAR_EVENTS, "de") == [
        "  - heute (ganztägig, bis Samstag 31.10.): Urlaub",
        "  - heute (ganztägig): Messe",
        "  - heute (bis 09:00 Uhr): Nachtdienst",
        "  - heute (bis morgen 10:00 Uhr): Rufbereitschaft",
        "  - übermorgen (ganztägig, bis Freitag 30.10.): Kurs",
        "  - Donnerstag 29.10. (ganztägig): Kaputt",
        "  - Donnerstag 29.10. 10:00 Uhr: Defekt",
    ]


def test_render_ongoing_and_multi_day_events_english() -> None:
    assert _calendar_block(CALENDAR_EVENTS, "en") == [
        "  - today (all day, until Saturday 2026-10-31): Urlaub",
        "  - today (all day): Messe",
        "  - today (until 09:00): Nachtdienst",
        "  - today (until tomorrow 10:00): Rufbereitschaft",
        "  - Wednesday 2026-10-28 (all day, until Friday 2026-10-30): Kurs",
        "  - Thursday 2026-10-29 (all day): Kaputt",
        "  - Thursday 2026-10-29 10:00: Defekt",
    ]


def test_translate_condition() -> None:
    assert set(CONDITIONS_EN) == set(CONDITIONS_DE)
    assert translate_condition("partlycloudy", "en") == "partly cloudy"
    assert translate_condition("clear-night", "en-GB") == "clear"
    assert translate_condition("partlycloudy", "de") == "teilweise bewölkt"
    # Unknown codes stay readable
    assert translate_condition("dust-storm", "en") == "dust storm"
    assert translate_condition("dust-storm", "de") == "dust-storm"
    assert translate_condition(None, "en") is None


def _hash(payload: dict, rules: str = "Rules", entity_id: str = "ai_task.a") -> str:
    return data_hash(payload, "de", rules=rules, entity_id=entity_id)


def test_data_hash_ignores_clock_but_not_daypart() -> None:
    later = {**PAYLOAD, "now": "2026-10-26T08:00:00+01:00"}
    assert _hash(later) == _hash(PAYLOAD)
    midday = {**later, "daypart": "midday"}
    assert _hash(midday) != _hash(PAYLOAD)
    next_day = {**PAYLOAD, "now": "2026-10-27T07:00:00+01:00"}
    assert _hash(next_day) != _hash(PAYLOAD)


def test_data_hash_covers_prompt_configuration() -> None:
    assert _hash(PAYLOAD, rules="Other rules") != _hash(PAYLOAD)
    assert _hash(PAYLOAD, entity_id="ai_task.b") != _hash(PAYLOAD)
    assert _hash({**PAYLOAD, "max_chars": 300}) != _hash(PAYLOAD)


def test_build_instructions() -> None:
    text = build_instructions(
        "Jetzt: …", global_prompt="GLOBAL", extra_prompt=" Sei knapp. ", language="de"
    )
    assert text == "GLOBAL\n\nSei knapp.\n\nDaten:\nJetzt: …"
    text = build_instructions(
        "Now: …", global_prompt="G", extra_prompt="", language="en"
    )
    assert text == "G\n\nData:\nNow: …"


def test_clean_output() -> None:
    assert clean_output('"Hallo Welt."') == "Hallo Welt."
    assert clean_output("„Hallo Welt.“") == "Hallo Welt."
    assert clean_output("```\nHallo\nWelt\n```") == "Hallo\nWelt"
    assert (
        clean_output("# Guten Abend 🌙  \r\n\n\n\nMarc  trainiert.")
        == "# Guten Abend 🌙\n\nMarc trainiert."
    )
    assert clean_output("Briefing: Hallo") == "Hallo"
    assert clean_output(None) == ""


def test_to_plain_text() -> None:
    markdown = (
        "# Hey Alexandra und Marc 🙌\n\n"
        "Heute steht um **17:30 Uhr** der Termin an. "
        "Draußen ist es **bewölkt bei 6 °C** ☁️, später Regen."
    )
    assert to_plain_text(markdown) == (
        "Hey Alexandra und Marc. Heute steht um 17:30 Uhr der Termin an. "
        "Draußen ist es bewölkt bei 6 °C, später Regen."
    )
    assert (
        to_plain_text("# Guten Morgen! ☀️\n\n- [Termin](https://x) um `9 Uhr` *jetzt*")
        == "Guten Morgen! Termin um 9 Uhr jetzt"
    )
    assert to_plain_text("# ☀️\n\nNur Text.") == "Nur Text."
    assert to_plain_text(None) == ""


def test_enforce_length() -> None:
    assert enforce_length("Kurz.", 200) == ("Kurz.", False)
    text = "Erster Satz ist hier. Zweiter Satz ist deutlich länger und passt nicht mehr rein."
    short, truncated = enforce_length(text, 40)
    assert truncated
    assert short == "Erster Satz ist hier."
    long_word = "Ein " + "sehr " * 30
    short, truncated = enforce_length(long_word, 50)
    assert truncated
    assert len(short) <= 50
    assert short.endswith("…")
