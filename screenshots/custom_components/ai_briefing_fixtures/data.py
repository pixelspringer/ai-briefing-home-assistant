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
            "bedroom": "# Good morning, Linda and Joachim ☀️\n\n"
            "Linda has **2 appointments** starting at **9 am**, Joachim is at "
            "the dentist at **10 am**, and Grandma turns **80** on Saturday. "
            "Outside it is **sunny at 8 °C** ☀️, up to **14 °C**.",
            "linda": "# Good morning, Linda 🥐\n\n"
            "Your team meeting starts at **9 am** and the customer meeting at "
            "**2 pm**. Outside it is **sunny at 8 °C** ☀️, up to **14 °C**, and "
            "your phone battery is at **45 %**.",
        },
        "fallback": "# Good morning ☀️\n\nOutside it is **sunny at 8 °C** ☀️, up to **14 °C** today.",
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
            "schlafzimmer": "# Guten Morgen, Linda und Joachim ☀️\n\n"
            "Linda hat heute **2 Termine** ab **9 Uhr**, Joachim ist um "
            "**10 Uhr** beim Zahnarzt und am Samstag wird Oma **80**. Draußen "
            "ist es **sonnig bei 8 °C** ☀️, später bis **14 °C**.",
            "linda": "# Guten Morgen, Linda 🥐\n\n"
            "Heute startet um **9 Uhr** deine Teambesprechung und um **14 Uhr** "
            "der Kundentermin. Draußen ist es **sonnig bei 8 °C** ☀️, bis "
            "**14 °C**, und dein Handyakku liegt bei **45 %**.",
        },
        "fallback": "# Guten Morgen ☀️\n\nDraußen ist es **sonnig bei 8 °C** ☀️, bis **14 °C**.",
    },
}


def texts(hass: HomeAssistant) -> dict[str, Any]:
    """Texts in the system language: German or English."""
    language = (hass.config.language or "en").split("-")[0].lower()
    return _TEXTS["de" if language == "de" else "en"]
