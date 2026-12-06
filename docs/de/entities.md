# Entitäten und Aktionen

## Entitäten

Pro Briefing, z. B. „Schlafzimmer“ (IDs bei deutscher Systemsprache):

| Entität | Inhalt |
| --- | --- |
| `sensor.ai_briefing_schlafzimmer` | die ersten 250 Zeichen als Zustand (schnelle Info), der vollständige Text steht in den Attributen `markdown` und `plain_text` |
| `button.ai_briefing_schlafzimmer_erzeugen` | erzeugt das Briefing sofort, auch ohne Änderungen |
| `sensor.ai_briefing_schlafzimmer_letzter_lauf` | Diagnose: Zeit des letzten Laufs; Ergebnis (neu erzeugt / übersprungen / Datenblock geprüft / Fehler), Dauer, Tokens und letzter Fehler als Attribute |
| `sensor.ai_briefing_schlafzimmer_prompt` | Diagnose, standardmäßig deaktiviert: Zeichenzahl des Prompts; Datenblock, Prompt, Rohantwort, gekürzte Antwort und Rohdaten als Attribute |
| `button.ai_briefing_schlafzimmer_datenblock_prufen` | Diagnose, standardmäßig deaktiviert: baut Datenblock und Prompt, ohne die KI aufzurufen |

Die Entitäts-IDs entstehen aus dem Gerätenamen „AI Briefing Schlafzimmer“ und den Entitätsnamen in der Systemsprache zum Zeitpunkt, an dem das Briefing angelegt wird. Bei englischer Systemsprache heißen sie z. B. `sensor.ai_briefing_bedroom` und `button.ai_briefing_bedroom_generate`. Du kannst sie in den Entitätseinstellungen umbenennen; die Beispiele auf dieser Seite nutzen die englischen IDs.

Die beiden deaktivierten Diagnose-Entitäten lassen sich bei Bedarf in den Entitätseinstellungen aktivieren.

![Geräteseite eines Briefings](assets/screenshots/device-light.png#only-light)
![Geräteseite eines Briefings](assets/screenshots/device-dark.png#only-dark)

Attribute des Briefing-Sensors:

| Attribut | Inhalt |
| --- | --- |
| `markdown` | der vollständige Text mit Überschrift, Fettdruck und Emojis, für Markdown-Karten |
| `plain_text` | der vollständige Text ohne Markdown-Syntax und ohne Emojis, ideal für TTS-Sprachausgabe und Push-Nachrichten |
| `generated_at` | Zeitpunkt der Erzeugung (ISO 8601) |
| `char_count` | Länge des Texts |
| `truncated` | `true`, wenn der Text am Satzende abgeschnitten werden musste, siehe [Prompt](prompt.md#zu-lange-antworten) |
| `addressed` | Namen der direkt angesprochenen Personen |
| `token_usage` | Token-Verbrauch des KI-Aufrufs, sofern die AI-Task-Integration ihn meldet; die Summe beider Aufrufe, wenn gekürzt werden musste, siehe [Datenschutz und Kosten](privacy.md#kosten-und-tokens) |
| `last_error` | Grund des letzten fehlgeschlagenen Laufs, sonst leer |
| `data_hash` | Fingerabdruck der Daten, mit dem Änderungen erkannt werden |

`markdown`, `plain_text` und `data_hash` sowie die langen Attribute des Prompt-Sensors werden nicht im Recorder gespeichert. Nach einem Neustart oder Reload werden der letzte Text sowie Zeitpunkt, Ergebnis und Dauer des letzten Laufs wiederhergestellt, ohne die KI aufzurufen.

## Aktion `ai_briefing.generate`

Erzeugt die gewählten Briefings sofort, auch wenn sich nichts geändert hat, und gibt das Ergebnis zurück. Als Ziel dient eine beliebige Entität eines Briefings oder sein Gerät; ohne Ziel werden alle Briefings erzeugt.

```yaml
action: ai_briefing.generate
target:
  entity_id: sensor.ai_briefing_schlafzimmer
response_variable: briefing
```

Antwort:

```yaml
briefings:
  - name: Schlafzimmer
    text: |-
      # Guten Morgen, Linda und Joachim ☀️

      Linda hat heute **2 Termine** ab **9 Uhr**, …
    plain_text: Guten Morgen, Linda und Joachim. Linda hat heute 2 Termine ab 9 Uhr, …
    generated_at: "2026-12-01T07:00:00+01:00"
    truncated: false
    addressed:
      - Linda
      - Joachim
    error: null
text: |-
  # Guten Morgen, Linda und Joachim ☀️

  Linda hat heute **2 Termine** ab **9 Uhr**, …
plain_text: Guten Morgen, Linda und Joachim. Linda hat heute 2 Termine ab 9 Uhr, …
```

- `briefings` enthält einen Eintrag pro gewähltem Briefing.
- `text` und `plain_text` auf oberster Ebene gibt es nur, wenn genau ein Briefing gewählt ist. Nutze dann `{{ briefing.text }}` (mit Markdown) bzw. `{{ briefing.plain_text }}` (ohne Markdown und Emojis, z. B. für `tts.speak`).
- Schlägt ein Briefing fehl, steht der Grund in seinem Feld `error`, sein `text` ist der bisherige Text (falls vorhanden) und die anderen werden trotzdem erzeugt. Die Aktion selbst schlägt nur fehl, wenn kein Briefing erzeugt werden konnte, z. B. weil die AI-Task-Entität nicht verfügbar ist.

## Diagnose

**Diagnosedaten herunterladen** im Drei-Punkte-Menü eines Briefing-Geräts (oder des Integrationseintrags für alle Briefings) liefert eine JSON-Datei mit Konfiguration, Rohdaten, Ergebnis, Dauer und letztem Fehler. Sie nennt außerdem die gewählte und die tatsächlich genutzte AI-Task-Entität. Was geschwärzt wird, steht unter [Datenschutz und Kosten](privacy.md#diagnose-und-logs).

## Fehler

Schlägt ein Lauf fehl, bleibt der bisherige Text stehen und `last_error` nennt den Grund. Antwortet die KI nicht innerhalb von 120 Sekunden, wird der Lauf abgebrochen. Fehlt die AI-Task-Entität, ist sie nicht verfügbar oder ist keine gewählt und kein Standard gesetzt, erscheint einmalig eine Warnung im Log und ein Hinweis unter *Einstellungen → Reparaturen*. Ursachen und Lösungen stehen unter [Fehlerbehebung](troubleshooting.md).
