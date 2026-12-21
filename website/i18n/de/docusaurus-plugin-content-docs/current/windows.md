---
sidebar_position: 4
title: Windows (Vorschau)
sidebar_label: Windows (Vorschau)
---

# Windows (Vorschau)

:::warning Vorschau

Die Windows-Version ist neu und auf echten Rechnern erst wenig getestet. Sie ordnet Fenster an, stapelt und
aktiviert sie, erkennt Monitore und hat zwei Beta-Funktionen: globale Kurzbefehle und Live-Vorschauen.
Fixieren, Trennlinien, Titelleisten und Autostart fehlen noch (siehe [Grenzen](#limitations)). Rückmeldungen über
[GitHub-Issues](https://github.com/jfschubert/FleetCommander/issues) sind willkommen – bitte mit der
Ausgabe von `fcwm.exe monitors` und `fcwm.exe windows`.

:::

fcwm läuft unter Windows 10 und 11 als einzelne `fcwm.exe` – ein Konsolenprogramm mit eingebauter Web-UI,
auf dem Zielrechner ist kein Python nötig. Es spricht direkt mit Windows (Win32) und sendet, wie unter
Plasma, nie Eingaben an die Clients.

## fcwm.exe bauen {#building-fcwmexe}

### Unter Windows {#on-windows}

In PowerShell:

```powershell
# 1. Python und Git, einmalig (oder die Installer von python.org / git-scm.com;
#    danach eine neue PowerShell öffnen, damit beide im PATH sind)
winget install -e --id Python.Python.3.13
winget install -e --id Git.Git

# 2. Quellcode und eine eigene Build-Umgebung
git clone https://github.com/jfschubert/FleetCommander.git
cd FleetCommander
py -m venv .venv
.venv\Scripts\python -m pip install pyyaml pyinstaller

# 3. Testen und bauen
.venv\Scripts\python -m unittest discover -s tests
.venv\Scripts\python -m PyInstaller --noconfirm packaging\windows\fcwm.spec   # -> dist\fcwm.exe
```

`.venv\Scripts\python` direkt aufzurufen umgeht das Aktivieren der venv, das die Standard-
Ausführungsrichtlinie von PowerShell blockiert. Später aktualisieren: `git pull` und Schritt 3 wiederholen.

### Zwei Varianten {#two-variants}

- `fcwm.exe` ist die schlanke Variante. Die Web-UI läuft im Browser, und `fcwm app` öffnet ebenfalls den Browser.
- `fcwm-app.exe` enthält zusätzlich PyQt6, sodass `fcwm app` (und ein Doppelklick auf die exe) ein eigenes
  Fenster öffnet. Sie ist deutlich größer (grob 150–250 MB). Vorher `pip install PyQt6-WebEngine` ausführen, dann:

  ```powershell
  .venv\Scripts\python -m PyInstaller --noconfirm packaging\windows\fcwm-app.spec   # -> dist\fcwm-app.exe
  ```

Das Wine-Skript unten baut nur `fcwm.exe`.

### Unter Linux mit Wine {#on-linux-with-wine}

```bash
packaging/windows/build-exe.sh        # -> dist/fcwm.exe
```

Das Skript installiert Windows-Python und PyInstaller in ein eigenes Wine-Präfix (`~/.cache/fcwm/wine`,
änderbar mit `WINEPREFIX`; Python-Version mit `PYTHON_VERSION`) und lässt `~/.wine` in Ruhe.

### In der CI {#in-ci}

Der Job `windows` in `.github/workflows/release.yml` baut die exe auf einem Windows-Runner, testet sie dort
kurz und hängt sie als `fcwm-<version>-windows-x64.exe` an das Release.

## Erster Start {#first-start}

1. Alle EVE-Clients auf **Fenstermodus** oder **festes Fenster** stellen – Vollbild-Clients lassen sich
   nicht verschieben.
2. In einem Terminal im Ordner mit `fcwm.exe`:

   ```powershell
   .\fcwm.exe monitors          # DISPLAY1, DISPLAY2 … mit Arbeitsbereich und Skalierung
   .\fcwm.exe init              # Startkonfiguration aus deinen Monitoren
   .\fcwm.exe windows           # erkannte EVE-Clients
   .\fcwm.exe apply -n          # Testlauf
   .\fcwm.exe web               # Web-UI auf http://127.0.0.1:8765/ – Fenster offen lassen
   ```

Die exe ist nicht signiert, SmartScreen warnt deshalb beim ersten Start (*Weitere Informationen → Trotzdem
ausführen*).

## Kurzbefehle und Vorschauen (Beta) {#beta-features}

**Globale Kurzbefehle** funktionieren, solange `fcwm web` oder `fcwm watch` läuft. Sie werden in der Web-UI
festgelegt, in derselben Schreibweise wie unter Linux (`Meta+1`, `Ctrl+Alt+Shift+I`; `Meta` ist die Windows-Taste).
Sie wechseln das Profil, springen zum nächsten oder vorherigen Profil und schalten die Fenster eines Stapels
durch. Mit der Profil-Option `minimize_stacked` werden die Clients eines Stapels unter dem obersten minimiert.

**Live-Vorschauen** zeigen die Clients deiner Vorschau-Felder als Miniaturbilder, die Windows selbst (DWM)
rendert – ohne Bildschirmaufnahme. Ein Klick auf eine Miniatur aktiviert den Client. Die Konfiguration ist wie
unter Linux (siehe [Vorschauen](previews.md)), mit diesen Lücken:

- noch keine Vorschau-Leisten auf Stapeln,
- `show: eve` ist nicht umgesetzt – die Vorschaubereiche sind immer sichtbar,
- minimierte Clients behalten ihr letztes Bild und bekommen noch kein Namensschild.

## Unterschiede zu Linux {#differences-from-linux}

| | Windows |
|---|---|
| Monitornamen (`output:`) | `DISPLAY1`, `DISPLAY2` … wie von `fcwm monitors` angezeigt |
| EVE-Client-Erkennung (`resource_class`) | `^exefile\.exe$` – die Programmdatei des Fensters, von `fcwm init` eingetragen |
| Backend | `win32` (`auto` wählt es) |
| Konfiguration | `%USERPROFILE%\.config\fcwm\config.yaml` (beachtet `XDG_CONFIG_HOME`) |
| Anzeigeskalierung | fcwm rechnet in physischen Pixeln, unterschiedliche Skalierung pro Monitor wird unterstützt |
| Fensterränder | der sichtbare Rahmen sitzt auf dem Feld; die unsichtbaren Ränder von Windows werden automatisch ausgeglichen |
| Neue Clients | per Abfrage alle 2 s erkannt, solange `fcwm web` / `fcwm watch` läuft |
| `fcwm app` | öffnet die Web-UI im Browser (die exe enthält kein Qt) |

## Grenzen {#limitations}

Unter Windows fehlen noch:

- das Fixieren von Fenstern,
- Trennlinien und ausgeblendete Titelleisten,
- Vorschau-Leisten auf Stapeln und `show: eve` für Vorschauen,
- Autostart / ein Hintergrunddienst – `fcwm web` läuft in seinem Terminalfenster,
- ein Installer, ein Icon und eine Code-Signatur,
- `fcwm cleanup`, `fcwm restart` (nur Linux).
