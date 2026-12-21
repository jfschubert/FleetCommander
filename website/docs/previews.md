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
Preview windows stay on top of other windows and never take the focus. Previews need KWin; the X11 backend has
no previews. On Windows there is a beta with DWM thumbnails (see [Windows](windows.md#beta-features)) that
supports preview slots but not the strips on stacks or `show: eve`.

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

## Main window with side previews

A wide monitor (e.g. 32:9) can show one big **main window** in the middle – all clients stacked on it – and
the clients as live previews on both sides. Split the previews with `share`: `"1/2"` is the first half of the
clients (sorted like the tiles, alphabetically or by the order of a stack), `"2/2"` the second half.

```yaml
profiles:
  Main-Previews:
    grids:
      center: {cols: 3, rows: 1, col_weights: [1, 2, 1]}   # left preview | main | right preview
    fill: [center]                                          # the main slot takes all clients, stacked
    blocked:
      "center:0": {label: Left, preview: all, share: "1/2"}
      "center:2": {label: Right, preview: all, share: "2/2"}
```

Use your own monitor alias instead of `center`. `share` is only valid on preview slots.

| Key | Values | Description |
|---|---|---|
| `share` | `"i/n"`, e.g. `"1/2"` | Show only the i-th of n equal parts of the clients. Default: all clients. |
| `columns` | `4` | Fixed number of tile columns, e.g. 4 columns for 31 clients gives 8 rows. Default `0`: chosen automatically. |

## Main window with a preview tile

Instead of a strip over a stack, the stack can share its cell with a preview tile: split the cell into a 2×1
subgrid, put the clients on the large part and a preview on the small part.

```yaml
subgrids:
  "center:1": {cols: 2, rows: 1, col_weights: [7, 3]}   # clients 70 %, preview 30 %
blocked:
  "center:1.2": {label: Previews, preview: all}
```

The clients fill `center:1.1` (stacked, as in any stack); the preview shows all clients as tiles in `center:1.2`.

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
| `size` | 5–100, default 18 | Size in percent of the slot. |
| `show` | `always` (default), `eve` | As for preview slots. |
| `shrink` | `false` (default), `true` | The clients keep the space beside the strip instead of lying under it. The clients resize as you change `size` or `edge`. |
| `source` | a stack (`"monitor:slot"`) | Stack whose clients and order the strip shows. Default: the stack the strip sits on. Use it when the strip is placed on a slot that is not the stack itself. |

The tiles always follow the stack order: the client on top of the stack comes first.
