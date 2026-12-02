"""Names, appointments and briefing texts of the fixtures in English and German."""

from __future__ import annotations

from typing import Any

from homeassistant.core import HomeAssistant

DOMAIN = "ai_briefing_fixtures"

_TEXTS: dict[str, dict[str, Any]] = {
    "en": {
        "ai_task": "Demo AI",
        "linda_work": "Linda's work",
        "joachim_work": "Joachim's work",
        "birthdays": "Birthdays",
        "weather": "Home",
        "phone_battery": "Linda's phone battery",
        "bedroom_window": "Bedroom window",
        "team_meeting": "Team meeting",
        "customer_meeting": "Customer meeting",
        "dentist": "Dentist",
        "grandma": "Grandma (80)",
        "briefings": {
            "bedroom": "Good morning Linda and Joachim! Linda has 2 appointments "
            "today, the first at **9 am**, and Joachim is at the dentist at "
            "**10 am**. Sunny and up to 14 °C.",
            "linda": "Good morning Linda, your team meeting starts at **9 am** "
            "and the customer meeting at **2 pm**. Sunny, up to 14 °C, and "
            "your phone is at 45 %.",
        },
        "fallback": "Good morning! Sunny and up to 14 °C today.",
    },
    "de": {
        "ai_task": "Demo-KI",
        "linda_work": "Arbeit Linda",
        "joachim_work": "Arbeit Joachim",
        "birthdays": "Geburtstage",
        "weather": "Zuhause",
        "phone_battery": "Akku Handy Linda",
        "bedroom_window": "Fenster Schlafzimmer",
        "team_meeting": "Teambesprechung",
        "customer_meeting": "Kundentermin",
        "dentist": "Zahnarzt",
        "grandma": "Oma (80)",
        "briefings": {
            "schlafzimmer": "Guten Morgen Linda und Joachim! Linda hat heute "
            "2 Termine, den ersten um **9 Uhr**, Joachim ist um **10 Uhr** beim "
            "Zahnarzt. Sonnig und bis 14 °C.",
            "linda": "Guten Morgen Linda, um **9 Uhr** beginnt deine "
            "Teambesprechung, um **14 Uhr** der Kundentermin. Sonnig, bis "
            "14 °C, und dein Handy hat noch 45 %.",
        },
        "fallback": "Guten Morgen! Heute sonnig und bis 14 °C.",
    },
}


def texts(hass: HomeAssistant) -> dict[str, Any]:
    """Texts in the system language: German or English."""
    language = (hass.config.language or "en").split("-")[0].lower()
    return _TEXTS["de" if language == "de" else "en"]
