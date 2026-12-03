# Installation und Entfernen

## HACS

[![Öffne deine Home-Assistant-Instanz und dieses Repository in HACS.](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=pixelspringer&repository=ai-briefing-home-assistant&category=integration)

Oder von Hand in HACS:

1. `https://github.com/pixelspringer/ai-briefing-home-assistant` als benutzerdefiniertes Repository vom Typ „Integration“ hinzufügen.
2. „AI Briefing“ herunterladen.
3. Home Assistant neu starten.

## Manuell

Den Ordner `custom_components/ai_briefing` aus dem [aktuellen Release](https://github.com/pixelspringer/ai-briefing-home-assistant/releases) nach `config/custom_components/ai_briefing` kopieren und Home Assistant neu starten.

## Integration hinzufügen

[![Öffne deine Home-Assistant-Instanz und richte AI Briefing ein.](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=ai_briefing)

Oder unter *Einstellungen → Geräte & Dienste → Integration hinzufügen → AI Briefing*. Dort wählst du die AI-Task-Entität, die alle Briefings schreibt. Bleibt das Feld leer, nutzt AI Briefing die Standard-Entität für Aufgaben zur Datengenerierung aus den KI-Vorschlägen von Home Assistant.

AI Briefing lässt sich nur einmal hinzufügen. Alle Briefings stecken in diesem einen Eintrag: Die Integrationsseite zeigt jedes Briefing als eigenes Gerät, und über **Briefing hinzufügen** legst du jeweils eines für eine Person oder eine Gruppe von Personen an (siehe [Einrichtung](setup.md)).

![Integrationsseite mit zwei Briefings](assets/screenshots/integration-light.png#only-light)
![Integrationsseite mit zwei Briefings](assets/screenshots/integration-dark.png#only-dark)

## Entfernen

**Ein einzelnes Briefing entfernen:** Auf der Integrationsseite das Drei-Punkte-Menü des Briefings öffnen und *Löschen* wählen. Gerät und Entitäten werden entfernt.

**Die Integration entfernen:**

1. Unter *Einstellungen → Geräte & Dienste → AI Briefing* das Drei-Punkte-Menü des Eintrags öffnen und *Löschen* wählen. Alle Briefings, Geräte und Entitäten sowie die [Reparatur-Hinweise](troubleshooting.md#reparaturen) von AI Briefing werden entfernt.
2. Mit HACS: AI Briefing in HACS öffnen, im Drei-Punkte-Menü *Entfernen* wählen und Home Assistant neu starten. Ohne HACS: `config/custom_components/ai_briefing` löschen und neu starten.

Was zurückbleibt und bei Bedarf von Hand aufgeräumt werden muss:

- Dashboard-Karten, Automationen und Skripte, die die Entitäten oder die Aktion `ai_briefing.generate` nutzen,
- der `logger`-Eintrag für `custom_components.ai_briefing`, falls du einen in der `configuration.yaml` angelegt hast,
- der aufgezeichnete Verlauf der Entitäten, bis der Recorder ihn löscht,
- die AI-Task-Integration selbst, die AI Briefing nur nutzt.
