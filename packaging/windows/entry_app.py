"""Entry point for the PyInstaller app build (fcwm-app.spec).

Like entry.py, but without arguments it opens the app window (`fcwm app`) directly,
so a double click on fcwm-app.exe starts the desktop app. Other arguments are passed on.
"""
import sys

from fcwm.cli import main

args = sys.argv[1:] or ["app"]
sys.exit(main(args))
