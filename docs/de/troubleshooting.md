# Fehlerbehebung

## Erste Schritte

1. **Ergebnis des letzten Laufs prüfen:** Der Sensor *Letzter Lauf* des Briefing-Geräts zeigt die Zeit und als Attribute Ergebnis (neu erzeugt, übersprungen, Datenblock geprüft oder Fehler), Dauer und letzten Fehler. Der Briefing-Sensor hat dasselbe Attribut `last_error`.
2. **Ansehen, was die KI bekommt:** Aktiviere den Sensor *Prompt* und den Button *Datenblock prüfen* des Briefings (Geräteseite → Entitäten → deaktivierte Entitäten → aktivieren). Drück *Datenblock prüfen* und lies die Attribute `data_block` und `prompt` des Prompt-Sensors. Nach einem echten Lauf zeigt `raw_response` die unveränderte Antwort und `shortened_response` die Antwort auf die Bitte ums Kürzen.
3. **Debug-Protokollierung aktivieren**, entweder mit *Debug-Protokollierung aktivieren* auf der Integrationsseite (beim Deaktivieren wird das Log heruntergeladen) oder in der `configuration.yaml`:

    ```yaml
    logger:
      logs:
        custom_components.ai_briefing: debug
    ```

    Drück dann *Erzeugen*. Das Log zeigt, ob ein Lauf übersprungen oder neu erzeugt wurde, welche AI-Task-Entität genutzt wurde, Zeichenzahlen, den Daten-Hash und ob die Antwort gekürzt werden musste – ohne den Prompt-Text selbst zu protokollieren (siehe [Datenschutz und Kosten](privacy.md#diagnose-und-logs)).

4. **Diagnosedaten herunterladen** im Drei-Punkte-Menü des Briefing-Geräts und an einen [Fehlerbericht](https://github.com/pixelspringer/ai-briefing-home-assistant/issues/new?template=bug_report.yml) hängen.

## Reparaturen

AI Briefing legt unter *Einstellungen → Reparaturen* einen Hinweis an, solange wegen der AI-Task-Entität kein Briefing erzeugt werden kann. Die Warnung erscheint einmal im Log; der Hinweis verschwindet nach dem nächsten erfolgreichen Lauf.

| Hinweis | Ursache | Lösung |
| --- | --- | --- |
| **AI-Task-Entität nicht verfügbar** (`ai_task_unavailable`) | Die gewählte AI-Task-Entität oder die Standard-Entität fehlt oder ist nicht verfügbar, z. B. weil ihre Integration nicht geladen wurde oder entfernt ist. | Die Integration prüfen, die die Entität bereitstellt, oder eine andere in den AI-Briefing-Optionen oder als Standard für Datengenerierung in den KI-Vorschlägen wählen. |
| **Keine AI-Task-Entität** (`ai_task_not_set`) | In AI Briefing ist keine Entität gewählt und Home Assistant hat keinen Standard für Datengenerierung. | Eine AI-Task-Entität in den AI-Briefing-Optionen wählen oder einen Standard in den KI-Vorschlägen festlegen. |

## Häufige Probleme

**„Der AI Task hat nicht innerhalb von 120 Sekunden geantwortet.“**
Anbieter oder Modell sind zu langsam oder nicht erreichbar. Besonders lokale Modelle brauchen bei der ersten Anfrage nach dem Laden lange. Nimm ein kleineres oder schnelleres Modell, prüf die Anbieter-Integration und drück dann *Erzeugen*.

**„Der AI Task ist fehlgeschlagen: …“**
Die AI-Task-Integration hat einen Fehler gemeldet, z. B. einen ungültigen API-Schlüssel, ein aufgebrauchtes Kontingent oder ein Modell, das keine Daten erzeugen kann. Der Text nach dem Doppelpunkt stammt von dieser Integration; teste dieselbe Entität unter *Entwicklerwerkzeuge → Aktionen* mit `ai_task.generate_data`.

**„Der AI Task hat eine leere Antwort geliefert.“**
Das Modell hat nichts Brauchbares geantwortet oder nur Anführungszeichen bzw. einen Codeblock. Prüf `raw_response` des Prompt-Sensors, probier ein anderes Modell oder vereinfache den Prompt.

**Der Text ist abgeschnitten oder `truncated` ist `true`.**
Die Antwort war auch nach der Bitte ums Kürzen länger als die maximale Länge und wurde am Satzende abgeschnitten. Erhöhe die maximale Länge des Briefings, nimm weniger Entitäten oder formuliere die Längenregel im Prompt strenger. Kleine Modelle ignorieren Längenvorgaben oft.

**Der Zustand endet mit „…“.**
Der Zustand zeigt nur die ersten 250 Zeichen. Für den vollständigen Text nimm das Attribut `markdown`.

**Der Text ändert sich nicht.**
Läufe werden übersprungen, solange sich nichts geändert hat; *Letzter Lauf* zeigt dann „Übersprungen, keine Änderung“. Änderungen der Konfiguration greifen beim nächsten geplanten Lauf. Mit *Erzeugen* rufst du die KI sofort auf.

**Der Text ändert sich zu oft oder kostet zu viel.**
Eine Entität mit ständig wechselndem Zustand erzwingt fast bei jedem Lauf einen neuen Aufruf. Such im Datenblock nach solchen Werten und lies [Datenschutz und Kosten](privacy.md#kosten-und-tokens).

**Die Aktion schlägt fehl mit „Für dieses Ziel wurde kein Briefing gefunden.“**
Das Ziel von `ai_briefing.generate` enthält keine Entität und kein Gerät von AI Briefing. Prüf die Entitäts-IDs; bei deutscher Systemsprache sind sie deutsch, siehe [Entitäten](entities.md).

**Die KI erfindet oder verwechselt Fakten.**
Prüf zuerst den Datenblock: Klare Anzeigenamen („Arbeit Linda“ statt „Kalender 2“) helfen der KI mehr als Regeln im Prompt. Der Standard-Prompt verbietet erfundene Fakten, aber kein Modell ist perfekt.

**„Unerwarteter Fehler: …“**
Das ist ein Fehler in AI Briefing. Bitte öffne einen [Fehlerbericht](https://github.com/pixelspringer/ai-briefing-home-assistant/issues/new?template=bug_report.yml) mit Diagnosedaten und Debug-Log.
