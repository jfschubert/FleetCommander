---
sidebar_position: 13
title: Previews
sidebar_label: Previews (experimental)
---

# Live previews

:::warning Experimental / work in progress

Previews work, but they are still being developed: behavior, options and the config format may change,
and there may be rough edges. Feedback via
[GitHub issues](https://github.com/jfschubert/FleetCommander/issues) is welcome.

:::

fcwm can show live images of your clients, like EVE-O Preview. They are rendered by KWin itself
(`WindowThumbnail`) – no screen capture – and are only shown while `fcwm web` / `fcwm watch` runs.
Preview windows stay on top of other windows and never take the focus. Previews need KWin; they are not
available with the X11 backend or on Windows yet.

## Preview slots

![A preview slot (bottom right) in the Fleet-Fight profile](/img/screenshots/fleet-fight-en.png)

A kept-free slot can become a preview slot (⚙ → Keep free / for other windows, then ⚙ → Edit (name, windows, preview) → "Preview"):

- `preview: all` – all clients,
- `preview: hidden` – only hidden clients (behind others in a stack, or minimized).

The slot shows the clients as tiles with character names; the active one is
highlighted and a click switches to the client.

**Order** (`source`): by default the tiles are sorted alphabetically. Pick a stack in the slot editor
("Order / stack") and the tiles follow that stack instead – the client on top of the stack comes first,
just like the stack's own order in the profile.

**Visible** (`show`): `always` (default, like EVE-O Preview – then also on top of other programs) or `eve`
(only while an EVE client is active).

```yaml
blocked:
  "right:3": {label: Alts, preview: hidden, show: eve}   # preview: all|hidden, show: always|eve
  "right:2": {label: Fleet, preview: all, source: "center:0"}   # tiles in the order of stack center:0
```

## Preview strip on a stack

⚙ → **Preview strip on this stack** adds a strip of live images along one edge of the stack.

```yaml
stack_previews:
  "center:0": {mode: stack, edge: right, size: 20}   # mode: stack|all
```

| Key | Values | Description |
|---|---|---|
| `mode` | `stack` (default), `all` | *The other (hidden) clients of this stack* or *all clients*. `stack` disappears by itself when nothing is hidden. |
| `edge` | `bottom` (default), `top`, `left`, `right` | Edge of the stack. |
| `size` | 5–60, default 18 | Size in percent of the slot. |
| `show` | `always` (default), `eve` | As for preview slots. |
| `source` | a stack (`"monitor:slot"`) | Stack whose clients and order the strip shows. Default: the stack the strip sits on. Use it when the strip is placed on a slot that is not the stack itself. |

The tiles always follow the stack order: the client on top of the stack comes first.
