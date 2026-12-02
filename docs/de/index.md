# AI Briefing für Home Assistant

AI Briefing schreibt kurze Briefings für deine Displays, standardmäßig mit höchstens 200 Zeichen. Jedes Briefing ist ein eigenes Gerät mit eigenen Personen, Entitäten, eigener Anrede und eigenem Zeitplan. Der Text landet in einem Sensor und lässt sich direkt in einer Markdown-Karte, per TTS oder als Benachrichtigung nutzen.

![Briefing in einer Markdown-Karte](assets/screenshots/example-1-light.png#only-light){ width="480" }
![Briefing in einer Markdown-Karte](assets/screenshots/example-1-dark.png#only-dark){ width="480" }

## Funktionen

- **Ein Gerät pro Display oder Zielgruppe:** z. B. „Schlafzimmer“ für Joachim und Linda, „Linda“ für ihr Büro.
- **Anrede:** Pro Briefing wählst du, welche Personen vorkommen und wer davon direkt angesprochen wird. Alle anderen werden in der dritten Person erwähnt.
- **Beliebige Entitäten je Person oder gemeinsam:** Kalender liefern Termine, Wetter die Vorhersage, To-do-Listen offene Aufgaben. Jede andere Entität liefert Zustand, Einheit und ein paar kurze Attribute.
- **Kalender-Vorlauf:** Jeder Kalender kann weiter vorausschauen als das Zeitfenster, z. B. 7 Tage für einen Geburtstagskalender.
- **Zeitplan:** Intervall von 30 Minuten bis täglich. Haben sich seit dem letzten Lauf weder Daten noch Tageszeit geändert, wird die KI nicht aufgerufen.
- **Vollständig anpassbarer Prompt:** Der Code liefert nur Fakten, alle Regeln stehen im Prompt.
- **Aktion `ai_briefing.generate`:** erzeugt Briefings auf Abruf und gibt den Text zurück, z. B. für TTS.
- **Diagnose:** Datenblock und Prompt pro Briefing ansehen, auch ohne die KI aufzurufen.
- **Kein KI-Aufruf beim Neustart:** Der letzte Text wird wiederhergestellt.

## Voraussetzungen

- Home Assistant **2026.3** oder neuer
- Eine [AI-Task](https://www.home-assistant.io/integrations/ai_task/)-Entität, z. B. von OpenAI, Google Gemini, Anthropic oder Ollama

AI Briefing schickt die gewählten Daten an den Anbieter dieser AI-Task-Entität. Lies vor der Auswahl [Datenschutz und Kosten](privacy.md).

## Nächste Schritte

1. Integration [installieren](installation.md).
2. Haupteintrag und erstes Briefing [einrichten](setup.md).
3. Mit den [Beispielen](examples.md) aufs Dashboard oder in eine Automation bringen.

Funktioniert etwas nicht? Siehe [Fehlerbehebung](troubleshooting.md) und [Einschränkungen und Sprachen](limitations.md).

!!! info "Immer aktuell"
    Alle Screenshots auf dieser Seite entstehen automatisch mit der aktuellen Home-Assistant-Version und den Beispielen aus dem Repository. Funktioniert ein Beispiel nicht mehr, schlägt der Build fehl, bevor die Seite veröffentlicht wird.

## Hilfe und Mitarbeit

- Fragen, Fehlerberichte und Wünsche: [Issue-Formulare](https://github.com/pixelspringer/ai-briefing-home-assistant/issues/new/choose), siehe auch [SUPPORT.md](https://github.com/pixelspringer/ai-briefing-home-assistant/blob/main/SUPPORT.md) (englisch). Issues bitte auf Englisch, damit andere die Antwort finden.
- Sicherheitslücken: [SECURITY.md](https://github.com/pixelspringer/ai-briefing-home-assistant/blob/main/SECURITY.md) (englisch).
- Code, Dokumentation oder Übersetzungen beitragen: [CONTRIBUTING.md](https://github.com/pixelspringer/ai-briefing-home-assistant/blob/main/CONTRIBUTING.md) (englisch).
- Versionshinweise: [GitHub Releases](https://github.com/pixelspringer/ai-briefing-home-assistant/releases).
