# Datenschutz und Kosten

## Was an die KI geht

AI Briefing selbst kontaktiert keinen externen Dienst. Für jedes erzeugte Briefing übergibt es einen Prompt an die gewählte [AI-Task](https://www.home-assistant.io/integrations/ai_task/)-Entität, und deren Integration schickt ihn an ihren Anbieter. Der Prompt besteht aus:

- dem globalen Prompt und dem Geräte-Prompt des Briefings,
- dem [Datenblock](prompt.md#datenblock): Datum, Uhrzeit und Tageszeit, die maximale Länge und die Anzeigenamen der Personen des Briefings,
- für jede gewählte Entität:
    - **Kalender:** Anzeigename des Kalenders und bis zu 8 Termine mit Uhrzeit, Titel und Ort (Beschreibungen werden nicht gesendet),
    - **Wetter:** Zustand, Temperaturen und Niederschlag,
    - **To-do-Listen:** bis zu 10 offene Aufgaben mit Fälligkeit,
    - **jede andere Entität:** Anzeigename, Zustand, Einheit und bis zu 6 kurze Attribute. Koordinaten, IDs, Bilder und Texte über 60 Zeichen werden übersprungen.

Mehr wird nicht gelesen: Nicht gewählte Entitäten werden nie gesendet, und die Personen eines Briefings liefern nur ihren Anzeigenamen (außer du wählst eine Personen-Entität zusätzlich als Entität, dann wird auch ihr Zustand wie `home` gesendet). Der Prompt-Sensor und der Button **Datenblock prüfen** zeigen genau, was gesendet würde, ohne die KI aufzurufen (siehe [Entitäten](entities.md)).

## Wohin es geht

- Bei einem **Cloud-Anbieter** (z. B. OpenAI, Google Gemini, Anthropic) verlässt der Prompt dein Netzwerk und wird nach den Bedingungen des Anbieters verarbeitet und ggf. gespeichert.
- Mit einem **lokalen Modell**, z. B. über die [Ollama](https://www.home-assistant.io/integrations/ollama/)-Integration, bleibt er in deinem Netzwerk. Lokale Modelle brauchen passende Hardware; kleine Modelle halten Längen- und Anrederegeln weniger zuverlässig ein, langsame können das Zeitlimit von 120 Sekunden erreichen.

Empfehlungen:

- Wähle nur Entitäten, deren Daten du dem Anbieter anvertrauen möchtest.
- Kalender und To-do-Listen enthalten oft die persönlichsten Texte. Ein eigener Kalender für das Briefing oder ein lokales Modell hält den Rest privat.
- Auch Anzeigenamen werden gesendet. „Akku Handy Linda“ ist unproblematisch, ein Name mit Adresse nicht.

## Diagnose und Logs

Ein persönliches Briefing lebt davon, dass viele persönliche Daten aus dem Haushalt zusammenfließen – von Namen und Terminen über Orte bis zu offenen Aufgaben und Sensorzuständen. **Diagnosedaten herunterladen** und das **Debug-Log** schwärzen bzw. vermeiden persönliche Inhalte deshalb bewusst strenger, als es bei vielen anderen Integrationen üblich ist.

**Diagnosedaten herunterladen** schwärzt:

- Briefing-, Personen- und Entitäts-Anzeigenamen (`name`) sowie die Listen der angesprochenen und weiteren Personen,
- Termintitel, Orte, Hinweise auf gemeinsame Termine und To-do-Aufgaben,
- freie Text-Zustände und String-Attribute anderer Entitäten (etwa Adressen, Zonennamen oder Notizen; sichtbar bleiben nur Zahlenwerte, `device_class` und technische Standardzustände wie `on`, `off`, `home`, `open` oder `locked`),
- eigene globale und Geräte-Prompts, Datenblock, Prompt sowie Roh-, gekürzten und fertigen Text (`markdown` und `plain_text`).

Sichtbar bleiben die technische Struktur und Konfiguration: Entitäts-IDs (wie `person.linda` oder `calendar.linda_work`), Prompt-Modi (`default` / `custom` / `none`), Zeitfenster, Vorlaufzeiten, Wetterwerte, Zahlenzustände, Einheiten, Ergebnisse, Zeiten, Token-Zahlen, Fehler und die AI-Task-Entität. Da Entitäts-IDs oder Gerätenamen im Home-Assistant-Rahmen der Datei weiterhin Namen enthalten können, prüfe die Datei kurz, bevor du sie an ein öffentliches Issue hängst.

Das **Debug-Log** (`custom_components.ai_briefing: debug`) protokolliert nur den technischen Ablauf (Zeitpunkte, genutzte AI-Task-Entität, Zeichenzahlen, Daten-Hash, Kürzungsversuche und Fehler) – **nicht** den Prompt, die Termine oder den erzeugten Text. Es nennt allerdings die Namen der Briefings und Entitäts-IDs; prüfe Log-Auszüge daher vor dem Veröffentlichen kurz.

Die Attribute des **Prompt-Sensors** (lokal in deinem Home Assistant, standardmäßig deaktiviert) enthalten dagegen bewusst den **vollständigen, ungeschwärzten Datenblock und Prompt**, damit du vor Ort genau prüfen kannst, was an die KI geht. Die langen Attribute werden nicht im Recorder gespeichert, sind aber für alle Benutzer deines Home Assistant sichtbar, solange der Sensor aktiviert ist – kopiere sie nicht ungeprüft in öffentliche Issues.

## Kosten und Tokens

**Anzahl der Aufrufe:**

- Jedes erzeugte Briefing ist ein KI-Aufruf. Ist die Antwort länger als die maximale Länge, bittet ein zweiter Aufruf um eine kürzere Fassung.
- Geplante Läufe sparen sich den Aufruf, wenn Daten, Datum, Tageszeit, Prompt und AI-Task-Entität unverändert sind und der letzte Lauf erfolgreich war. Das Intervall ist deshalb eine Obergrenze:

| Intervall | Geplante Läufe pro Tag und Briefing |
| --- | --- |
| alle 30 Minuten | 48 |
| stündlich | 24 |
| alle 2 / 4 / 6 / 12 Stunden | 12 / 6 / 4 / 2 |
| täglich | 1 |

- Der Button **Erzeugen**, die Aktion `ai_briefing.generate` und Automationen, die sie nutzen, rufen die KI immer auf.
- Jeder Wert im Datenblock zählt als Änderung. Messwerte (Zustände mit Einheit oder State-Klasse) und Kommazahl-Attribute werden auf eine Nachkommastelle gerundet und die aktuelle Temperatur auf ganze Grad, aber eine Entität, deren Zustand sich ständig ändert (z. B. Stromverbrauch), löst fast bei jedem Lauf einen Aufruf aus. Wähle lieber langsam veränderliche Entitäten oder ein längeres Intervall.

**Größe eines Aufrufs:** Globaler Standard-Prompt und Standard-Geräte-Prompt haben zusammen knapp 2.000 Zeichen, ein Datenblock typischerweise einige hundert bis etwa 2.000 Zeichen. Der Zustand des Prompt-Sensors zeigt die tatsächliche Zeichenzahl; als Faustregel entspricht ein Token etwa 4 Zeichen englischem Text, bei deutschem Text sind es etwas weniger. Die Antwort ist durch die maximale Länge begrenzt, etwa 75 bis 100 Tokens bei 300 Zeichen. Was das kostet, hängt vom Modell ab; ein lokales Modell verursacht keine API-Kosten.

**`token_usage`:** Das Attribut zeigt die Token-Zahlen des Laufs, sofern die AI-Task-Integration sie in ihrer Antwort mitliefert. Viele tun das nicht, dann ist es leer. Musste eine zu lange Antwort gekürzt werden, ist es die Summe beider Aufrufe, auch wenn die gekürzte Antwort nicht verwendet wird. Die genauen Zahlen zeigt die Verbrauchsübersicht deines Anbieters.
