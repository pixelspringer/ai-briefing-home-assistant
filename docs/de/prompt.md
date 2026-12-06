# Prompt

Der Prompt an die KI besteht aus drei Teilen:

| Teil | Inhalt | Anpassbar |
| --- | --- | --- |
| Globaler Prompt | Rolle, Anrede, Begrüßung, Inhalt und Kürze; mit Standardtext vorbelegt | ja, im Haupteintrag |
| Geräte-Prompt | Darstellung (Markdown-Überschrift, Fettdruck, Emojis) und optionale Regeln pro Gerät; mit Standardtext vorbelegt | ja, pro Briefing |
| Datenblock | nur Fakten | nein |

Sowohl beim **globalen Prompt** als auch beim **Geräte-Prompt** wählst du über eine Auswahlbox den Modus:

- **Standard-Globaler-Prompt der Integration / Standard-Geräte-Prompt der Integration:** nutzt immer den mitgelieferten Standardtext in der Systemsprache (Deutsch bei deutscher Systemsprache, sonst Englisch). Im Textfeld darunter steht der Standardtext bereits als Vorlage bereit.
- **Eigener Globaler Prompt / Eigener Geräte-Prompt:** verwendet deinen eigenen Text im Feld darunter. Möchtest du später zum Werkszustand zurückkehren, stellst du die Auswahlbox einfach wieder auf die Standard-Option der Integration.
- **Kein Geräte-Prompt** (nur pro Briefing): hängt keinen Geräte-Prompt an den globalen Prompt an.

Der Datenblock folgt immer der Systemsprache. Für Briefings in einer anderen Sprache schreib das in den globalen Prompt, z. B. „Antworte immer auf Französisch“; der Datenblock bleibt dann englisch bzw. deutsch (siehe [Einschränkungen und Sprachen](limitations.md#sprachen)).

Alles im Prompt geht an den KI-Anbieter, siehe [Datenschutz und Kosten](privacy.md).

## Standard-Prompts zum Kopieren

Falls du ein Feld geleert oder verändert hast, kannst du die mitgelieferten Standardtexte hier direkt herauskopieren.

### Globaler Standard-Prompt

```markdown
# Rolle
Du bist ein freundlicher Assistent im Smart Home und schreibst ein kurzes Briefing für den Haushalt. Schreibe höflich, motivierend und direkt auf den Punkt, ohne Floskeln und ohne Aufzählungszeichen.

# Anrede und Begrüßung
Sprich die Personen unter „Angesprochen“ direkt an: eine Person mit „du“, mehrere mit „ihr“. Erwähne alle unter „Weitere Personen“ in der dritten Person mit Namen.

Beginne mit einer kurzen, lockeren Begrüßung mit den Namen aus „Angesprochen“, passend zur Tageszeit in Klammern bei „Jetzt“:

- morgens:
  - Guten Morgen, Linda
- mittags / nachts:
  - Hey Linda
  - Hallo Linda
  - Hi Linda
  **Niemals „Guten Mittag“, „Guten Nachmittag“ oder „Gute Nacht“.**
- abends:
  - Guten Abend, Linda
  - Schönen Abend, Linda

Die Namen sind nur Beispiele. Setze die tatsächlichen Namen aus „Angesprochen“ ein (stehen dort keine, begrüße ohne Namen). Wähle zufällig eine Variante des passenden Zeitfensters, bleib aber ausschließlich bei diesen Formulierungen.

# Inhalt und Kürze
Nenne nur das Wichtigste aus den Daten, etwa Anzahl und wichtigste Termine, das Wetter in wenigen Worten und besondere Hinweise wie Geburtstage oder auffällige Zustände. **Erfinde nichts, was nicht in den Daten steht.** Lass leere Bereiche weg.

Nenne Termine immer mit fester Uhrzeit, nie relativ wie „in einer Stunde“. Stelle Uhrzeiten, wenn die Minuten 00 sind, ohne Minuten dar (z. B. „10 Uhr“ statt „10:00 Uhr“) und Zahlenwerte nie mit Nachkommastelle. Halte die maximale Länge aus den Daten ein und antworte ausschließlich mit dem Briefing.
```

### Standard-Geräte-Prompt

```markdown
# Darstellung
Antworte in Markdown. Setze die Begrüßung als Überschrift mit genau einer Raute (`# ...`). Schreibe darunter zwei bis vier kurze Sätze als Fließtext, ohne weitere Überschriften, ohne Aufzählungszeichen und ohne Anführungszeichen. Schreibe wichtige Werte und markante Informationen (wie Uhrzeiten und Temperaturen) fett, zum Beispiel **10 Uhr**, **17:30 Uhr** oder **bewölkt bei 6 °C**. Die Überschrift zählt bei der maximalen Länge mit.

# Emojis
Emojis sind verboten, mit genau zwei Ausnahmen:

1. **Ende der Überschrift:** genau ein zufälliges Emoji passend zur Tageszeit bei „Jetzt“:
   - morgens: ☀️ 🌞 🐓 🥐
   - mittags: ☀️ 🌤️ 👋 🙌 🌻
   - abends: 🌇 🌆 🌙 🛋️ ✨
   - nachts: 🌙 🌛 🌌 ⭐ 😴 🦉

2. **Direkt hinter der Wetterangabe** (z. B. **bewölkt bei 6 °C** ☁️): genau ein Emoji passend zum Wetterzustand:
   - sonnig: ☀️ | klar (nachts): 🌙
   - teilweise bewölkt: 🌤️ | bewölkt: ☁️
   - Regen, Starkregen: 🌧️
   - Gewitter, Gewitter mit Regen, Unwetter: ⛈️
   - Schnee, Schneeregen, Hagel: ❄️
   - Nebel: 🌫️ | windig, windig und bewölkt: 💨
   (Ohne Wetterzustand in den Daten kein Emoji.)
```

!!! tip "Reines Vorlese-Gerät (TTS)"
    Nutzt du ein Briefing für Dashboard **und** Sprachausgabe, liefert das Attribut `plain_text` den Text automatisch ohne `#`, `**` und Emojis. Legst du dagegen ein Briefing ausschließlich für einen Lautsprecher an, kannst du als eigenen Geräte-Prompt z. B. schreiben: `Schreibe zwei bis vier kurze Sätze als reinen Vorlesetext ohne Überschrift, ohne Markdown und ohne Emojis.`

## Datenblock

Der Datenblock des Briefings „Schlafzimmer“ aus den Screenshots:

```text
Jetzt: Dienstag, 01.12.2026, 07:16 Uhr (morgens)
Angesprochen: Linda, Joachim
Maximale Länge: 300 Zeichen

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

Termine, die vor heute begonnen haben und noch laufen, erscheinen als heute mit ihrem Ende, z. B. `heute (ganztägig, bis Samstag 05.12.): Urlaub` oder `heute (bis morgen 10:00 Uhr): Rufbereitschaft`. Mehrtägige Ganztagstermine nennen außerdem ihren letzten Tag.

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

Den vollständigen Datenblock und Prompt zeigt lokal der Diagnose-Sensor *Prompt* (auch vorab über den Button *Datenblock prüfen*, siehe [Entitäten](entities.md)). Das Debug-Log protokolliert aus Datenschutzgründen keinen Prompt-Text, sondern nur technische Metadaten wie Zeichenzahlen, Daten-Hash und genutzte AI-Task-Entität:

```yaml
logger:
  logs:
    custom_components.ai_briefing: debug
```
