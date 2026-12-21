---
sidebar_position: 4
title: Windows (preview)
sidebar_label: Windows (preview)
---

# Windows (preview)

:::warning Preview

The Windows version is new and has had little testing on real machines. It arranges, stacks and activates
windows and detects monitors; the rest is still missing (see [Limitations](#limitations)). Reports via
[GitHub issues](https://github.com/jfschubert/FleetCommander/issues) are welcome – please include the
output of `fcwm.exe monitors` and `fcwm.exe windows`.

:::

fcwm runs on Windows 10 and 11 as a single `fcwm.exe` – a console program with the web UI built in, no
Python needed on the target machine. It talks to Windows directly (Win32), like on Plasma it never sends
input to the clients.

## Building fcwm.exe

### On Windows

In PowerShell:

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

Calling `.venv\Scripts\python` directly avoids activating the venv, which PowerShell's default execution
policy blocks. To update later: `git pull` and repeat step 3.

### Two variants

- `fcwm.exe` is the lean build. The web UI runs in the browser, and `fcwm app` opens the browser too.
- `fcwm-app.exe` also bundles PyQt6, so `fcwm app` (and a double click on the exe) opens its own window.
  It is much larger (roughly 150–250 MB). Build it with `pip install PyQt6-WebEngine` first, then:

  ```powershell
  .venv\Scripts\python -m PyInstaller --noconfirm packaging\windows\fcwm-app.spec   # -> dist\fcwm-app.exe
  ```

The Wine script below builds only `fcwm.exe`.

### On Linux with Wine

```bash
packaging/windows/build-exe.sh        # -> dist/fcwm.exe
```

The script installs Windows Python and PyInstaller into a Wine prefix of its own (`~/.cache/fcwm/wine`,
override with `WINEPREFIX`; Python version with `PYTHON_VERSION`) and leaves `~/.wine` alone.

### In CI

The `windows` job of `.github/workflows/release.yml` builds the exe on a Windows runner, smoke-tests it
there and attaches it to the release as `fcwm-<version>-windows-x64.exe`.

## First start

1. Set every EVE client to **Windowed** or **Fixed window** – fullscreen clients can't be moved.
2. In a terminal in the folder with `fcwm.exe`:

   ```powershell
   .\fcwm.exe monitors          # DISPLAY1, DISPLAY2 … with work area and scale
   .\fcwm.exe init              # starter config from your monitors
   .\fcwm.exe windows           # detected EVE clients
   .\fcwm.exe apply -n          # dry run
   .\fcwm.exe web               # web UI on http://127.0.0.1:8765/ – keep the window open
   ```

The exe is unsigned, so SmartScreen warns on first start (*More info → Run anyway*).

## Differences from Linux

| | Windows |
|---|---|
| Monitor names (`output:`) | `DISPLAY1`, `DISPLAY2` … as shown by `fcwm monitors` |
| EVE client match (`resource_class`) | `^exefile\.exe$` – the program file of the window, written by `fcwm init` |
| Backend | `win32` (`auto` picks it) |
| Config | `%USERPROFILE%\.config\fcwm\config.yaml` (honours `XDG_CONFIG_HOME`) |
| Display scaling | fcwm works in physical pixels, mixed scaling per monitor is supported |
| Window edges | the visible frame is placed on the slot; Windows' invisible resize borders are added automatically |
| New clients | noticed by polling every 2 s while `fcwm web` / `fcwm watch` runs |
| `fcwm app` | opens the web UI in the browser (the exe has no Qt) |

## Limitations {#limitations}

Not there yet on Windows:

- global hotkeys and locking windows in place,
- separator lines, previews and hidden title bars,
- autostart / a background service – `fcwm web` runs in its terminal window,
- an installer, an icon and code signing,
- `fcwm cleanup`, `fcwm restart` (Linux-only).
