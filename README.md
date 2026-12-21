<img src="fcwm/static/fcwm.svg" alt="FleetCommander" width="96" align="right">

# FleetCommander (fcwm)

🇩🇪 [Deutsche Version](README.de.md) · 📖 **[Documentation](https://jfschubert.github.io/FleetCommander/)**

Arranges EVE Online clients on KDE Plasma (Wayland **and** X11) using a grid per monitor – and, as a
preview, on Windows 10/11. Profiles define which character goes into which slot. Control it from the CLI,
a global hotkey or the web UI.

fcwm only arranges, switches and previews windows – it never sends input to clients (same category as
EVE-O Preview). Tested with Plasma 6.8 / KWin 6.8 (Wayland).

![FleetCommander layout editor](website/static/img/screenshots/layout-en.png)

## Features

- **Per-monitor grids** with draggable grid lines, spans and nested **subgrids** for smaller clients
- **Profiles** with character assignments, automatic filling, **stacks** and **overflow** slots
- **Auto placement**: clients are placed as soon as they log in (simultaneous logins are batched)
- **Window zones**: keep slots free for a browser, RIFT, an editor … – stack matching windows there or
  catch every newly opened window in one slot
- **Global hotkeys** for switching layouts and cycling stacks, **lock** windows in place
- **Live previews** *(experimental)* like EVE-O Preview, rendered by KWin (no screen capture; Windows: beta
  with DWM thumbnails): always on top, tiles in the same order as the stack
- Hidden **title bars** and **separator lines** between clients
- **Web UI** with a drag & drop profile editor (English / German)

### Not just for EVE

Window zones work with any window, so fcwm is also a general grid tiler for KDE Plasma. I use it at work to
arrange my development environment: IDE, terminals, browser and chat each get a fixed spot, and a hotkey
switches between layouts.

## Install (Linux)

Every [release](https://github.com/jfschubert/FleetCommander/releases) has packages for Arch, Debian/Ubuntu
and Fedora plus a Python wheel; the release notes list the install command. To build from source on Arch:

```bash
git clone https://github.com/jfschubert/FleetCommander.git
cd FleetCommander/packaging/arch
makepkg -si                          # builds, runs the tests, installs
fcwm init                            # starter config -> ~/.config/fcwm/config.yaml
systemctl --user enable --now fcwm   # runs with your Plasma session
```

Building the Debian/Fedora packages yourself: see [`packaging/README.md`](packaging/README.md).
Dependencies, updating and uninstalling: [Installation](https://jfschubert.github.io/FleetCommander/docs/installation/).

## Windows (preview)

The Windows version places windows and stacks and detects monitors. Two features are in beta: global
hotkeys (profiles, next/previous profile, stack cycling) and live previews (DWM thumbnails). Locking,
separator lines, title bars and autostart are not there yet. Build `fcwm.exe` yourself:

On Windows 10/11, in PowerShell:

```powershell
# 1. Python and Git, once (or the installers from python.org / git-scm.com;
#    then open a new PowerShell so both are on PATH)
winget install -e --id Python.Python.3.13
winget install -e --id Git.Git

# 2. Source and a build environment of its own
git clone https://github.com/jfschubert/FleetCommander.git
cd FleetCommander
py -m venv .venv
.venv\Scripts\python -m pip install pyyaml pyinstaller

# 3. Test and build
.venv\Scripts\python -m unittest discover -s tests
.venv\Scripts\python -m PyInstaller --noconfirm packaging\windows\fcwm.spec   # -> dist\fcwm.exe
```

Calling `.venv\Scripts\python` directly avoids activating the venv, which PowerShell's default
execution policy blocks. To update later: `git pull` and repeat step 3.

On Linux with Wine (downloads Windows Python into a separate Wine prefix, `~/.cache/fcwm/wine`):

```bash
packaging/windows/build-exe.sh                         # -> dist/fcwm.exe
```

Two variants: `fcwm.exe` (lean, `fcwm app` opens the browser) and `fcwm-app.exe` (bundles PyQt6, opens its
own window; much larger). For the app variant: `pip install PyQt6-WebEngine`, then
`.venv\Scripts\python -m PyInstaller --noconfirm packaging\windows\fcwm-app.spec` -> `dist\fcwm-app.exe`.

Then on Windows: `fcwm.exe init`, `fcwm.exe web` and open http://127.0.0.1:8765/. Set the EVE
clients to windowed or fixed-window mode. The exe is unsigned, so SmartScreen warns on first start.
More: [Windows](https://jfschubert.github.io/FleetCommander/docs/windows/).

## Quick start

```bash
fcwm monitors            # output names + work area
fcwm windows             # detected EVE clients
fcwm apply -n            # dry run with the default profile
fcwm apply Fleet-Fight   # apply a profile
fcwm watch --initial     # place clients automatically when they log in
fcwm web                 # web UI on http://127.0.0.1:8765/ (includes the listener)
```

The full CLI and configuration reference, the web UI guide and more are in the
**[documentation](https://jfschubert.github.io/FleetCommander/)** (sources in [`website/`](website/)).

Tests: `python3 -m unittest discover -s tests`

Want to translate fcwm into your language? See [Translations](https://jfschubert.github.io/FleetCommander/docs/translations/).

## License

GPL-3.0 – see [LICENSE](LICENSE). The app icon is original artwork of this project; UI icons are from [Lucide](https://lucide.dev) (ISC).

EVE Online® and Fenris Creations™ and all related logos and other elements are trademarks of Fenris Creations
(formerly CCP Games). FleetCommander is an unofficial third-party tool and is not affiliated with, endorsed or
approved by Fenris Creations. Details: [NOTICE](NOTICE).
