---
sidebar_position: 22
title: Architecture & development
---

# Architecture & development

## Module structure

```text
fcwm/
  geometry.py      Rect, Insets, GridSpec, grid calculation (pure math, tested)
  monitors.py      Monitor (as the layout sees it), primary monitor
  config.py        load + validate YAML/JSON, edit/write back profiles
  layout.py        filter EVE windows, profile -> concrete placements, stacks
  backends/base.py Window, Placement, Backend interface (list/move/stack/activate, listener)
  platforms/       everything that talks to the operating system – one Platform per system
    base.py        Platform interface: backend, monitors, overlays, title bars, service, cleanup
    linux/         KDE Plasma (Wayland + X11):
      kwin.py        KWin backend: JS script via D-Bus, reply via the journal
      x11.py         wmctrl / xdotool (X11 only)
      monitors.py    monitor detection via kscreen-doctor (fallback xrandr)
      titlebar.py    title bars via KWin window rules
      separators.py  separator lines between clients (KWin QML overlay)
      previews.py    preview slots with live images (KWin QML, WindowThumbnail)
    windows/       Windows 10/11 (in progress: placement and monitors, no hotkeys/overlays yet):
      api.py         Win32 calls via ctypes, per-monitor DPI awareness
      backend.py     list/move/raise/activate windows (visible frame, invisible borders added back)
      monitors.py    monitors with work area, scale and model name
  app.py           shared logic for CLI and web (apply, preview, state)
  autoplace.py     listener thread, debounce/batch placement, hotkeys, locking, events (SSE)
  i18n.py          message lookup (strings in fcwm/locales/)
  locales/         translations: web/<lang>.json, server/<lang>.json
  cli.py, web.py   front ends
  maintenance.py   fcwm init / open / reload / restart / cleanup
  static/          web UI – no build step, plain files served by web.py:
    index.html       markup + icon sprite
    css/app.css      styles
    js/*.js          classic scripts in load order: i18n, core, model, cells, settings, move,
                     profiles, render, gridlines, controls (shared global scope)
packaging/         systemd service, menu entry, distribution packages (arch/PKGBUILD …),
                   windows/ (PyInstaller spec for fcwm.exe, Wine build script)
website/           this documentation (Docusaurus)
```

## Running from a checkout

```bash
./fcwm.sh apply -n          # or: python3 -m fcwm apply -n
```

`fcwm.sh` also works as the target of a KDE shortcut.

## Tests

```bash
python3 -m unittest discover -s tests
```

## Documentation

The docs live in `website/` (Docusaurus 3, English + German):

```bash
cd website
npm ci
npm start               # English dev server
npm run start:de        # German dev server
npm run build           # static site for both locales in website/build/
```

German translations are in `website/i18n/de/`. The site is published by
`.github/workflows/docs.yml` (GitHub Pages) or `.gitlab-ci.yml` (GitLab Pages); `DOCS_URL` and
`DOCS_BASE_URL` override the site URL and base path.

### Screenshots

The screenshots in the docs and on the front page come from `website/screenshots/take.py`. It starts an
isolated web UI with the demo config (placeholder characters only) and renders every page offscreen in
English and German (needs PyQt6-WebEngine):

```bash
python3 website/screenshots/take.py
```

## Releases

`packaging/bump-version.sh X.Y.Z "changelog line"` (or `packaging\bump-version.ps1` on Windows) sets the version in every place it is recorded. Pushing
the tag `vX.Y.Z` runs `.github/workflows/release.yml`: tests, a version check, the Arch, Debian and Fedora
packages, `fcwm.exe` (built and smoke-tested on a Windows runner) plus wheel and sdist, and a GitHub release with all files and `SHA256SUMS`. Details:
[`packaging/README.md`](https://github.com/jfschubert/FleetCommander/blob/master/packaging/README.md#releasing-a-new-version).
