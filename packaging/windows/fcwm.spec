# PyInstaller spec: fcwm.exe for Windows – one file, console program (CLI and `fcwm web`).
#
#   pip install pyyaml pyinstaller
#   pyinstaller --noconfirm packaging/windows/fcwm.spec      -> dist/fcwm.exe
#
# Must run on Windows (PyInstaller does not cross-compile); CI does it in release.yml.
# PyQt6 stays out: `fcwm app` then opens the web UI in the browser instead.
from pathlib import Path

from PyInstaller.utils.hooks import collect_submodules

ROOT = Path(SPECPATH).resolve().parents[1]

a = Analysis(
    [str(ROOT / "packaging" / "windows" / "entry.py")],
    pathex=[str(ROOT)],
    # web UI and translations are found next to the modules (Path(__file__).parent / ...)
    datas=[(str(ROOT / "fcwm" / "static"), "fcwm/static"),
           (str(ROOT / "fcwm" / "locales"), "fcwm/locales")],
    # the platform modules are imported lazily inside functions
    hiddenimports=collect_submodules("fcwm"),
    excludes=["PyQt6", "tkinter"],
)
pyz = PYZ(a.pure)
exe = EXE(
    pyz, a.scripts, a.binaries, a.datas, [],
    name="fcwm",
    console=True,
    upx=False,
)
