<img src="fcwm/static/fcwm.svg" alt="FleetCommander" width="96" align="right">

# FleetCommander (fcwm)

🇬🇧 [English version](README.md) · 📖 **[Dokumentation](https://jfschubert.github.io/FleetCommander/de/)**

Ordnet EVE-Online-Clients unter KDE Plasma (Wayland **und** X11) anhand eines Rasters pro Monitor an – und,
als Vorschau, unter Windows 10/11. Profile legen fest, welcher Charakter in welchem Slot landet. Steuerung
per CLI, globalem Kurzbefehl oder Web-UI.

fcwm ordnet Fenster nur an, schaltet und zeigt Vorschauen – es sendet nie Eingaben an Clients (gleiche
Kategorie wie EVE-O Preview). Getestet mit Plasma 6.8 / KWin 6.8 (Wayland).

![FleetCommander Layout-Editor](website/static/img/screenshots/layout-de.png)

## Funktionen

- **Raster pro Monitor** mit ziehbaren Rasterlinien, Spans und verschachtelten **Subgrids** für kleinere Clients
- **Profile** mit Charakter-Zuweisungen, automatischem Auffüllen, **Stapeln** und **Überlauf**-Feldern
- **Auto-Platzierung**: Clients werden beim Einloggen platziert (gleichzeitige Logins werden gesammelt)
- **Fensterzonen**: Felder für Browser, RIFT, Editor … frei halten – passende Fenster dort stapeln oder
  jedes neu geöffnete Fenster in einem Feld auffangen
- **Globale Kurzbefehle** zum Layout-Wechsel und Stapel-Durchschalten, Fenster **fixieren**
- **Live-Vorschauen** *(experimentell)* wie EVE-O Preview, gerendert von KWin (ohne Bildschirmaufnahme; Windows: Beta mit DWM-Miniaturansichten):
  immer im Vordergrund, Kacheln in derselben Reihenfolge wie der Stapel
- Ausgeblendete **Titelleisten** und **Trennlinien** zwischen Clients
- **Web-UI** mit Drag-&-Drop-Profil-Editor (Deutsch / Englisch)

### Nicht nur für EVE

Fensterzonen funktionieren mit jedem Fenster – fcwm ist damit auch ein allgemeiner Raster-Fenstermanager für
KDE Plasma. Ich nutze es auch bei der Arbeit, um meine Entwicklungsumgebung anzuordnen: IDE, Terminals, Browser
und Chat bekommen jeweils einen festen Platz, und ein Kurzbefehl wechselt zwischen den Layouts.

## Installation (Linux)

Jedes [Release](https://github.com/jfschubert/FleetCommander/releases) enthält Pakete für Arch, Debian/Ubuntu
und Fedora sowie ein Python-Wheel; die Release-Notes nennen den Installationsbefehl. Unter Arch aus dem
Quellcode bauen:

```bash
git clone https://github.com/jfschubert/FleetCommander.git
cd FleetCommander/packaging/arch
makepkg -si                          # baut, führt die Tests aus, installiert
fcwm init                            # Startkonfiguration -> ~/.config/fcwm/config.yaml
systemctl --user enable --now fcwm   # läuft mit der Plasma-Sitzung
```

Debian-/Fedora-Pakete selbst bauen: siehe [`packaging/README.md`](packaging/README.md).
Abhängigkeiten, Aktualisieren und Deinstallieren: [Installation](https://jfschubert.github.io/FleetCommander/de/docs/installation/).

## Windows (Vorschau)

Die Windows-Version platziert und stapelt Fenster und erkennt Monitore. Zwei Funktionen sind Beta: globale
Kurzbefehle (Profile, nächstes/vorheriges Profil, Stapel durchschalten) und Live-Vorschauen (DWM-Miniaturansichten).
Fixieren, Trennlinien, Titelleisten und Autostart fehlen noch. `fcwm.exe` selbst bauen:

Unter Windows 10/11, in PowerShell:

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
Ausführungsrichtlinie von PowerShell blockiert. Später aktualisieren: `git pull` und Schritt 3
wiederholen.

Unter Linux mit Wine (lädt Windows-Python in ein eigenes Wine-Präfix, `~/.cache/fcwm/wine`):

```bash
packaging/windows/build-exe.sh                         # -> dist/fcwm.exe
```

Zwei Varianten: `fcwm.exe` (schlank, `fcwm app` öffnet den Browser) und `fcwm-app.exe` (enthält PyQt6 und
öffnet ein eigenes Fenster; deutlich größer). Für die App-Variante: `pip install PyQt6-WebEngine`, dann
`.venv\Scripts\python -m PyInstaller --noconfirm packaging\windows\fcwm-app.spec` -> `dist\fcwm-app.exe`.

Danach unter Windows: `fcwm.exe init`, `fcwm.exe web` und http://127.0.0.1:8765/ öffnen. Die
EVE-Clients auf Fenstermodus oder festes Fenster stellen. Die exe ist nicht signiert, SmartScreen
warnt deshalb beim ersten Start. Mehr: [Windows](https://jfschubert.github.io/FleetCommander/de/docs/windows/).

## Schnellstart

```bash
fcwm monitors            # Anschlussnamen + Arbeitsbereich
fcwm windows             # erkannte EVE-Clients
fcwm apply -n            # Testlauf mit dem Standardprofil
fcwm apply Fleet-Fight   # Profil anwenden
fcwm watch --initial     # Clients beim Einloggen automatisch platzieren
fcwm web                 # Web-UI auf http://127.0.0.1:8765/ (inkl. Listener)
```

Die vollständige CLI- und Konfigurationsreferenz, die Anleitung zur Web-UI und mehr stehen in der
**[Dokumentation](https://jfschubert.github.io/FleetCommander/de/)** (Quellen in [`website/`](website/)).

Tests: `python3 -m unittest discover -s tests`

fcwm in deine Sprache übersetzen? Siehe [Übersetzungen](https://jfschubert.github.io/FleetCommander/de/docs/translations/).

## Lizenz

GPL-3.0 – siehe [LICENSE](LICENSE). Das App-Icon ist eine eigene Gestaltung dieses Projekts; die UI-Symbole stammen von [Lucide](https://lucide.dev) (ISC).

EVE Online® und Fenris Creations™ sowie alle zugehörigen Logos und Elemente sind Marken von Fenris Creations
(ehemals CCP Games). FleetCommander ist ein inoffizielles Drittanbieter-Tool und steht in keiner Verbindung zu
Fenris Creations. Details: [NOTICE](NOTICE).
