# Einrichtung

## Haupteintrag

Das Zahnrad der Integration öffnet die Einstellungen, die für alle Briefings gelten:

- **AI-Task-Entität** (optional): leer lassen, um die Standard-Entität für Aufgaben zur Datengenerierung aus den KI-Vorschlägen von Home Assistant zu nutzen. Ist keine Entität gewählt und kein Standard gesetzt, lässt sich der Eintrag nicht speichern.
- **Globaler Prompt:** Tonalität und alle Regeln. Mit einem Standardtext vorbelegt; Feld leeren stellt ihn wieder her. Siehe [Prompt](prompt.md).

## Briefings

**Briefing hinzufügen** legt ein Briefing an, das Zahnrad eines Briefings (*Briefing bearbeiten*) bearbeitet es. Beides führt durch dieselben Schritte:

1. **Grunddaten:** Name und Personen. Der Name muss eindeutig sein; er wird Teil des Gerätenamens („AI Briefing Schlafzimmer“) und der Entitäts-IDs.
2. **Anrede:** wer direkt angesprochen wird, ausgewählt aus den Personen. Erscheint nur, wenn Personen gewählt sind. Ist niemand ausgewählt, werden alle Personen angesprochen.
3. **Entitäten:** ein Feld pro Person plus „Gemeinsame Entitäten“
4. **Kalender-Vorlauf:** erscheint nur, wenn Kalender gewählt sind; leer bedeutet Zeitfenster
5. **Text und Zeitplan:** Zusatz-Prompt, maximale Länge, Zeitfenster, Intervall, Startzeit

![Schritt 1: Name und Personen](assets/screenshots/flow-basics-light.png#only-light)
![Schritt 1: Name und Personen](assets/screenshots/flow-basics-dark.png#only-dark)

![Schritt 3: Entitäten je Person und gemeinsam](assets/screenshots/flow-entities-light.png#only-light)
![Schritt 3: Entitäten je Person und gemeinsam](assets/screenshots/flow-entities-dark.png#only-dark)

Optionen in Schritt 5:

| Option | Bereich | Standard |
| --- | --- | --- |
| Zusatz-Prompt | freier Text, ergänzt den globalen Prompt nur für dieses Briefing | leer |
| Maximale Länge | 60 bis 500 Zeichen, in Zehnerschritten | 200 |
| Zeitfenster | 1 bis 168 Stunden, für Wetter, To-do-Listen und Kalender ohne eigenen Vorlauf | 12 Std. |
| Intervall | alle 30 Minuten, stündlich, alle 2, 4, 6 oder 12 Stunden, täglich | stündlich |
| Startzeit | erster Lauf des Tages | 05:00 |

!!! tip "Tipp"
    Klare Anzeigenamen helfen der KI: „Helligkeit Schlafzimmer“ ist hilfreich, „Beleuchtungsstärke“ nicht.

Speichern des Haupteintrags oder eines Briefings lädt die Integration neu, erzeugt aber keinen neuen Text. Der nächste geplante Lauf bemerkt die Änderung und ruft die KI auf; mit **Erzeugen** siehst du das Ergebnis sofort.

## Zeitplan

Der erste Lauf des Tages ist zur Startzeit, alle weiteren folgen im Intervall:

| Intervall | Startzeit | Läufe |
| --- | --- | --- |
| alle 6 Stunden | 05:00 | 05:00, 11:00, 17:00, 23:00 |
| alle 4 Stunden | 05:00 | 05:00, 09:00, 13:00, 17:00, 21:00, 01:00 |
| stündlich | 05:15 | jeweils Viertel nach |
| täglich | 05:00 | 05:00 |

Ein Lauf ruft die KI nur auf, wenn sich Daten, Datum, Tageszeit, Prompt oder die genutzte AI-Task-Entität geändert haben oder der vorige Lauf fehlgeschlagen ist. Die Tageszeiten sind Morgen ab 05:00, Mittag ab 11:00, Abend ab 17:00 und Nacht ab 22:00. Sonst bleibt der bisherige Text stehen. Deshalb verlangt der Standard-Prompt Uhrzeiten statt relativer Angaben wie „in einer Stunde“.

Der Button **Erzeugen** und die Aktion `ai_briefing.generate` rufen die KI immer auf, auch wenn sich nichts geändert hat.
