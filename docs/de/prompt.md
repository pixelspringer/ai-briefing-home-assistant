# Prompt

Der Prompt an die KI besteht aus drei Teilen:

| Teil | Inhalt | Anpassbar |
| --- | --- | --- |
| Globaler Prompt | Tonalität und alle Regeln; mit einem Standardtext vorbelegt | ja, im Haupteintrag |
| Zusatz-Prompt | Ergänzungen für ein Briefing, z. B. „Am Wochenende keine Arbeitstermine“ | ja, pro Briefing |
| Datenblock | nur Fakten | nein |

Beim Einrichten ist das Feld „Globaler Prompt“ mit einem Standardtext in der Systemsprache vorbelegt (Deutsch bei deutscher Systemsprache, sonst Englisch) und wird mit ihm gespeichert. Leerst du das Feld, nutzt AI Briefing wieder den Standardtext der aktuellen Systemsprache. Der Datenblock folgt immer der Systemsprache. Für Briefings in einer anderen Sprache schreib das in den globalen Prompt, z. B. „Antworte immer auf Französisch“; der Datenblock bleibt dann englisch bzw. deutsch (siehe [Einschränkungen und Sprachen](limitations.md#sprachen)).

Alles im Prompt geht an den KI-Anbieter, siehe [Datenschutz und Kosten](privacy.md).

## Datenblock

Der Datenblock des Briefings „Schlafzimmer“ aus den Screenshots:

```text
Jetzt: Dienstag, 01.12.2026, 07:16 Uhr (Morgen)
Angesprochen: Linda, Joachim
Maximale Länge: 200 Zeichen

Linda:
- Arbeit Linda (nächste 12 Std.): 2 Termine
  - heute 09:00 Uhr: Teambesprechung
  - heute 14:00 Uhr: Kundentermin
- Akku Handy Linda: 45 % (device_class: battery)

Joachim:
- Arbeit Joachim (nächste 12 Std.): 1 Termin
  - heute 10:00 Uhr: Zahnarzt

Gemeinsam:
- Zuhause: aktuell sonnig, 8 °C; nächste 12 Std.: sonnig, max 14 °C, min 9 °C, Regenwahrscheinlichkeit bis 0 %
  - heute: sonnig, max 14 °C, min 6 °C, Regenwahrscheinlichkeit 0 %
- Geburtstage (nächste 7 Tage): 1 Termin
  - Samstag 05.12. (ganztägig): Oma (80)
- Fenster Schlafzimmer: off (device_class: window)
```

Steht derselbe Termin in mehreren persönlichen Kalendern, vermerkt der Datenblock das („auch Joachim“).

## Zu lange Antworten

Der Prompt gibt der KI die maximale Länge vor. Hält sie sich nicht daran, kürzt die Integration die Antwort. Zuerst bekommt die KI den vollständigen Prompt noch einmal mit einem Hinweis, wie lang ihre Antwort war. So bleiben Begrüßung, Anrede und Form erhalten. Ist der Text dann immer noch zu lang, wird er am Satzende abgeschnitten und das Attribut `truncated` ist `true`. Anführungszeichen oder Codeblöcke um die Antwort werden entfernt.

Die Bitte ums Kürzen ist ein zweiter KI-Aufruf, pro Lauf höchstens einer. Passiert das oft, verlange im Prompt kürzere Antworten oder erhöhe die maximale Länge des Briefings.

## Grenzen des Datenblocks

Damit der Prompt kurz bleibt, enthält der Datenblock pro Entität höchstens:

| Entität | Inhalt |
| --- | --- |
| Kalender | die nächsten 8 Termine im Vorlauf: Uhrzeit, Titel, Ort |
| Wetter | aktueller Zustand und Temperatur, stündliche Vorhersage zusammengefasst über das Zeitfenster, Tagesvorhersage für bis zu 3 Tage im Zeitfenster |
| To-do-Liste | bis zu 10 offene Aufgaben; Fälligkeiten innerhalb des Zeitfensters |
| Jede andere Entität | Zustand, Einheit und bis zu 6 kurze Attribute (keine IDs, Koordinaten oder Texte über 60 Zeichen) |

## Debug-Log

Das Debug-Log zeigt ebenfalls den vollständigen Prompt:

```yaml
logger:
  logs:
    custom_components.ai_briefing: debug
```
