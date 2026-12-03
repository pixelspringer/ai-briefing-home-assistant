# AI Briefing für Home Assistant

**Persönliche, KI-geschriebene Kurz-Briefings für deinen Alltag mit Home Assistant.**

AI Briefing fasst frei wählbare Home-Assistant-Entitäten (wie Termine, Wetter, offene To-dos, Tür- und Fensterstatus, Schließstatus usw.) in wenigen freundlichen Sätzen zusammen – standardmäßig bis 300 Zeichen.

- **Immer für konkrete Personen gedacht:** Jedes Briefing richtet sich an **eine oder mehrere Personen** in deinem Haushalt – zum Beispiel an dich allein oder gemeinsam an die Familie. Darum wählst du beim Einrichten eines Briefings zuerst die Personen aus, legst die Anrede fest und ordnest ihnen (oder allen gemeinsam) die gewünschten Entitäten zu.
- **Unabhängig vom Ausgabegerät:** Wo und wie das Briefing ausgegeben wird, ist völlig offen: als Karte auf einem Dashboard (egal ob auf dem **Handy**, Tablet oder einem **Wanddisplay** an der Wand) oder ganz ohne Dashboard per Sprachausgabe über einen **Lautsprecher** bzw. als **Push-Benachrichtigung**. Jedes Briefing liefert den Text sowohl formatiert (`markdown`) als auch bereinigt zum Vorlesen (`plain_text`).

> ### Guten Morgen, Linda und Joachim ☀️
> Linda hat heute **2 Termine** ab **9 Uhr**, Joachim ist um **10 Uhr** beim Zahnarzt und am Samstag wird Oma **80**. Draußen ist es **sonnig bei 8 °C** ☀️, später bis **14 °C**.

![Briefing in einer Markdown-Karte](assets/screenshots/example-1-light.png#only-light){ width="480" }
![Briefing in einer Markdown-Karte](assets/screenshots/example-1-dark.png#only-dark){ width="480" }

## Funktionen

- **Ein Briefing pro Person oder Personengruppe:** Jedes Briefing wird in Home Assistant als eigenes Gerät eingerichtet – z. B. eines für Linda allein und eines gemeinsam für Linda und Joachim, jeweils mit eigenen Entitäten, eigener Anrede, eigenem Geräte-Prompt und eigenem Zeitplan.
- **Anrede:** Pro Briefing wählst du aus den beteiligten Personen aus, wer direkt angesprochen wird. Alle anderen werden in der dritten Person erwähnt.
- **Frei wählbare Entitäten je Person oder gemeinsam:** Jede Entität liefert Zustand, Einheit und ein paar kurze Attribute; Kalender, Wetter und To-do-Listen steuern zusätzlich automatisch Termine, Vorhersagen und offene Aufgaben bei.
- **Kalender-Vorlauf:** Jeder Kalender kann weiter vorausschauen als das Zeitfenster, z. B. 7 Tage für einen Geburtstagskalender.
- **Zeitplan:** Intervall von 30 Minuten bis täglich. Haben sich seit dem letzten Lauf weder Daten noch Tageszeit geändert, wird die KI nicht aufgerufen.
- **Vollständig anpassbare Prompts:** Der Code liefert nur Fakten. Rolle, Anrede und Inhalt stehen im globalen Prompt, die Darstellung (Markdown-Überschrift, Fettdruck, Emojis) im Geräte-Prompt.
- **Aktion `ai_briefing.generate`:** erzeugt Briefings auf Abruf und liefert sowohl `text` (Markdown) als auch `plain_text` (bereinigt für TTS und Push).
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
