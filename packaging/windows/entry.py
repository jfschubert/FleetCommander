"""Entry point for the PyInstaller build (fcwm.spec): the same as `python -m fcwm`."""
import sys

from fcwm.cli import main

sys.exit(main())
