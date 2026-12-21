---
slug: /
sidebar_position: 1
title: Einführung
description: FleetCommander (fcwm) ordnet EVE-Online-Clients unter KDE Plasma in einem Raster pro Monitor an.
---

# FleetCommander

**FleetCommander** (`fcwm`) ordnet EVE-Online-Clients unter KDE Plasma (Wayland **und** X11) anhand eines
Rasters pro Monitor an – und, als Vorschau, unter [Windows 10/11](windows.md). Profile legen fest, welcher
Charakter in welchem Feld landet. Gesteuert wird per CLI, globalem Kurzbefehl oder über die eingebaute Web-UI.

## Funktionen

- **Raster pro Monitor** mit verschiebbaren Rasterlinien, Spalten-/Zeilen-Spans und verschachtelten
  **Subgrids** für kleinere Clients.
- **Profile**: Charaktere Feldern zuweisen, freie Felder automatisch auffüllen, Layouts per Kurzbefehl wechseln.
- **Stapel**: mehrere Clients teilen sich einen Platz; ein Kurzbefehl schaltet reihum durch.
- **Auto-Platzierung**: ein Listener platziert Clients, sobald sie sich einloggen – gleichzeitige Logins werden gesammelt.
- **Fensterzonen**: Felder für andere Programme frei halten (Browser, RIFT, Editor …), passende Fenster dort
  stapeln oder jedes neu geöffnete Fenster in einem Feld auffangen.
- **Live-Vorschauen** *(experimentell)* wie EVE-O Preview, gerendert von KWin selbst (ohne Bildschirmaufnahme),
  immer im Vordergrund und in derselben Reihenfolge wie der Stapel. Unter Windows als Beta mit DWM-Miniaturansichten.
- **Fixieren**, ausgeblendete **Titelleisten** und **Trennlinien** zwischen Clients.
- **Web-UI** mit Drag-&-Drop-Profil-Editor, auf Deutsch und Englisch.

fcwm ordnet Fenster nur an, schaltet und zeigt Vorschauen – es **sendet nie Eingaben an Clients** (gleiche
Kategorie wie EVE-O Preview). Getestet mit Plasma 6.8 / KWin 6.8 (Wayland).

## Nicht nur für EVE

[Fensterzonen](window-zones.md) funktionieren mit jedem Fenster – fcwm ist damit auch ein allgemeiner
Raster-Fenstermanager für KDE Plasma. Ich nutze es auch bei der Arbeit, um meine Entwicklungsumgebung
anzuordnen: IDE, Terminals, Browser und Chat bekommen jeweils einen festen Platz, und ein Kurzbefehl wechselt
zwischen den Layouts.

## Wie geht es weiter?

- [Installation](installation.md) – Pakete, Abhängigkeiten, das Arch-Paket selbst bauen.
- [Windows](windows.md) – `fcwm.exe` bauen und starten (Vorschau).
- [Schnellstart & CLI](quick-start.md) – die ersten Befehle und alle Befehle im Überblick.
- [Web-UI](web-ui.md) – der Profil-Editor.
- [Konfigurationsreferenz](configuration.md) – alle Schlüssel der `config.yaml`.
