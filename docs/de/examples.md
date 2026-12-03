# Beispiele und Anwendungsfälle

Alle Beispiele stammen aus dem Ordner [`examples/`](https://github.com/pixelspringer/ai-briefing-home-assistant/tree/main/examples). Jede Karte unten wird in ein echtes Home Assistant geladen und automatisch fotografiert, jede Automation wird geladen und geprüft, Code und Bild passen also immer zusammen. Die Beispiele verwenden die Entitäts-IDs einer englischen Systemsprache, z. B. `sensor.ai_briefing_bedroom`.

## Anwendungsfälle

Dasselbe Briefing lässt sich beliebig ausgeben – als Karte auf einem Dashboard, ganz ohne Dashboard über einen Lautsprecher oder als Benachrichtigung:

| Anwendungsfall | Umsetzung |
| --- | --- |
| **Dashboard** auf Handy, Tablet oder Wanddisplay | Eine Markdown-Karte mit dem Attribut `markdown`, siehe [Dashboard](#dashboard). Ein Intervall von 30 oder 60 Minuten hält es aktuell; unveränderte Daten rufen die KI nicht auf. |
| **Sprachausgabe (TTS)** über einen Lautsprecher | Eine Automation ruft `ai_briefing.generate` auf (oder liest `plain_text` direkt aus) und übergibt den Text an `tts.speak`, z. B. morgens oder nach dem Wecker – siehe [Vorlesen](#vorlesen). |
| **Push-Nachricht** aufs Handy | Eine Automation schickt `plain_text` über die Companion-App, siehe [Push-Nachricht](#push-nachricht). |

## Dashboard

### Briefing mit Uhrzeit der Erzeugung

![Briefing mit Uhrzeit](assets/screenshots/example-1-light.png#only-light){ width="480" }
![Briefing mit Uhrzeit](assets/screenshots/example-1-dark.png#only-dark){ width="480" }

```yaml
--8<-- "examples/dashboard.yaml:briefing"
```

### Briefing mit Button zum erneuten Erzeugen

![Briefing mit Button](assets/screenshots/example-2-light.png#only-light){ width="480" }
![Briefing mit Button](assets/screenshots/example-2-dark.png#only-dark){ width="480" }

```yaml
--8<-- "examples/dashboard.yaml:button"
```

### Reiner Text ohne Kartenrahmen

Eine Begrüßung oben auf einem Wanddisplay:

![Reiner Text](assets/screenshots/example-3-light.png#only-light){ width="480" }
![Reiner Text](assets/screenshots/example-3-dark.png#only-dark){ width="480" }

```yaml
--8<-- "examples/dashboard.yaml:text-only"
```

Mit `text_only: true` blendet die Karte Rahmen und Hintergrund aus, sodass Überschrift und Fließtext frei oben auf dem Dashboard stehen.

### Diagnose: Datenblock und Prompt

![Diagnose](assets/screenshots/example-4-light.png#only-light){ width="480" }
![Diagnose](assets/screenshots/example-4-dark.png#only-dark){ width="480" }

```yaml
--8<-- "examples/dashboard.yaml:diagnostics"
```

## Automationen

### Vorlesen

Das Briefing an Wochentagen morgens erzeugen und vorlesen:

```yaml
--8<-- "examples/automations.yaml:morning"
```

Oder fünf Minuten nach dem Wecker eines Handys mit der Home-Assistant-Companion-App (Android liefert den Sensor für den nächsten Wecker):

```yaml
--8<-- "examples/automations.yaml:alarm"
```

Beide nutzen `briefing.plain_text`, damit Überschriften-Rauten, Fettdruck-Sternchen und Emojis nicht mit vorgelesen werden. Erzeugen auf Abruf ruft die KI immer auf; um Aufrufe zu sparen, lies stattdessen den vorhandenen Text mit `state_attr('sensor.ai_briefing_bedroom', 'plain_text')`.

### Push-Nachricht

Jeden neuen Text aufs Handy schicken:

```yaml
--8<-- "examples/automations.yaml:push"
```
