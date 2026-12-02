# Einschränkungen und Sprachen

## Bekannte Einschränkungen

- **Ein Eintrag pro Home Assistant.** AI Briefing lässt sich nur einmal hinzufügen. Darin legst du beliebig viele Briefings an; sie teilen sich eine AI-Task-Entität und einen globalen Prompt. Unterschiede in Darstellung oder Inhalt pro Briefing gehören in den Geräte-Prompt.
- **Setzt AI Task voraus.** Die Briefings schreibt eine AI-Task-Entität (Home Assistant 2026.3 oder neuer). Qualität, Länge und Geschwindigkeit hängen von Anbieter und Modell ab.
- **Keine Live-Aktualisierung.** Ein Briefing entsteht nur zu den geplanten Zeiten, mit dem Button *Erzeugen* oder der Aktion `ai_briefing.generate`. Änderungen zwischen zwei Läufen, z. B. ein neuer Termin, erscheinen erst beim nächsten Lauf. Übersprungene Läufe behalten den alten Text, deshalb sollte der Prompt Uhrzeiten statt relativer Angaben verlangen.
- **Kurzer Zustand.** Der Zustand einer Home-Assistant-Entität fasst höchstens 255 Zeichen, deshalb zeigt der Briefing-Sensor die ersten 250 Zeichen. Der vollständige Text (bis 500 Zeichen) steht in den Attributen `markdown` und `plain_text`, die nicht im Recorder gespeichert werden; der Verlauf enthält nur den gekürzten Zustand.
- **Begrenzte Daten pro Entität:** bis zu 8 Termine pro Kalender, 10 Aufgaben pro To-do-Liste, 3 Vorhersagetage und 6 kurze Attribute pro Entität, siehe [Prompt](prompt.md#grenzen-des-datenblocks).
- **Entitäts-IDs folgen der Systemsprache** zum Zeitpunkt, an dem ein Briefing angelegt wird; ein späterer Sprachwechsel benennt sie nicht um.
- **Keine Faktenprüfung.** Die KI kann etwas falsch lesen oder erfinden. Der Datenblock hält die Fakten kurz und eindeutig, der Text wird aber nicht überprüft.

## Sprachen

| Teil | Sprachen |
| --- | --- |
| Oberfläche (Einrichtung, Optionen, Entitäten, Reparaturen, Fehler) | Englisch, Deutsch |
| Datenblock und Standard-Prompt | Deutsch bei deutscher Systemsprache, Englisch bei allen anderen |
| Briefing-Text | jede Sprache, die das Modell beherrscht; im globalen Prompt festlegen, z. B. „Antworte immer auf Spanisch“ |
| Dokumentation | Deutsch, [Englisch](https://pixelspringer.github.io/ai-briefing-home-assistant/) |

Übersetzungen der Oberfläche sind willkommen: `translations/<sprache>.json` mit denselben Schlüsseln wie `en.json` anlegen. Datenblock und Standard-Prompt in einer weiteren Sprache erfordern Änderungen am Code. Siehe [CONTRIBUTING.md](https://github.com/pixelspringer/ai-briefing-home-assistant/blob/main/CONTRIBUTING.md#translations) (englisch).
