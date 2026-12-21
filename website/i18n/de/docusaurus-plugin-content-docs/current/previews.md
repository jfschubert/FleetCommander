---
sidebar_position: 13
title: Vorschauen
sidebar_label: Vorschauen (experimentell)
---

# Live-Vorschauen

:::warning Experimentell / in Arbeit

Vorschauen funktionieren, sind aber noch in Entwicklung: Verhalten, Optionen und Konfigurationsformat können
sich ändern, und es kann noch Ecken und Kanten geben.
Rückmeldungen über [GitHub-Issues](https://github.com/jfschubert/FleetCommander/issues) sind willkommen.

:::

fcwm kann Live-Bilder deiner Clients zeigen, wie EVE-O Preview. Gerendert werden sie von KWin selbst
(`WindowThumbnail`) – ohne Bildschirmaufnahme – und nur, solange `fcwm web` / `fcwm watch` läuft.
Vorschaufenster liegen über anderen Fenstern und nehmen nie den Fokus. Vorschauen brauchen KWin; mit dem
X11-Backend gibt es sie nicht. Unter Windows gibt es eine Beta mit DWM-Miniaturansichten (siehe
[Windows](windows.md#beta-features)), ohne Stapel-Leisten und ohne `show: eve`.

## Vorschau-Felder {#preview-slots}

![Ein Vorschau-Feld (unten rechts) im Profil Fleet-Fight](/img/screenshots/fleet-fight-de.png)

Ein frei gehaltenes Feld kann zum Vorschau-Feld werden (⚙ → Frei halten / für andere Fenster, dann ⚙ → Bearbeiten (Name, Fenster, Vorschau) → „Vorschau“):

- `preview: all` – alle Clients,
- `preview: hidden` – nur verdeckte Clients (hinten im Stapel bzw. minimiert).

Das Feld zeigt die Clients als Kacheln mit Charakternamen; der aktive ist
hervorgehoben, ein Klick wechselt zum Client.

**Reihenfolge** (`source`): Standardmässig sind die Kacheln alphabetisch sortiert. Wird im Feld-Editor ein
Stapel gewählt („Reihenfolge / Stapel“), folgen die Kacheln diesem Stapel – der oberste Client des Stapels
kommt zuerst, genau wie in der Stapel-Reihenfolge im Profil.

**Sichtbar** (`show`): `always` (Standard, wie EVE-O Preview – liegt dann auch über anderen Programmen) oder
`eve` (nur solange ein EVE-Client aktiv ist).

```yaml
blocked:
  "right:3": {label: Alts, preview: hidden, show: eve}   # preview: all|hidden, show: always|eve
  "right:2": {label: Fleet, preview: all, source: "center:0"}   # Kacheln in der Reihenfolge von Stapel center:0
```

## Vorschau-Leiste auf einem Stapel {#preview-strip-on-a-stack}

⚙ → **Vorschau-Leiste auf diesem Stapel** fügt eine Leiste mit Live-Bildern an einer Kante des Stapels hinzu.

```yaml
stack_previews:
  "center:0": {mode: stack, edge: right, size: 20}   # mode: stack|all
```

| Schlüssel | Werte | Beschreibung |
|---|---|---|
| `mode` | `stack` (Standard), `all` | *Die anderen (verdeckten) Clients dieses Stapels* oder *alle Clients*. `stack` verschwindet von selbst, wenn nichts verdeckt ist. |
| `edge` | `bottom` (Standard), `top`, `left`, `right` | Kante des Stapels. |
| `size` | 5–60, Standard 18 | Grösse in Prozent des Feldes. |
| `show` | `always` (Standard), `eve` | Wie bei Vorschau-Feldern. |
| `source` | ein Stapel (`"monitor:feld"`) | Stapel, dessen Clients und Reihenfolge die Leiste zeigt. Standard: der Stapel, auf dem die Leiste sitzt. Nützlich, wenn die Leiste auf einem Feld liegt, das nicht der Stapel selbst ist. |

Die Kacheln folgen immer der Stapel-Reihenfolge: Der oberste Client des Stapels kommt zuerst.
