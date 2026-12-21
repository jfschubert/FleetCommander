# PyInstaller spec: fcwm-app.exe for Windows – one file, the desktop app variant.
# Same as fcwm.spec, but PyQt6 (with WebEngine) is included, so `fcwm app` opens a
# real window instead of the browser. The file is much larger (Chromium inside).
#
#   pip install pyyaml pyinstaller PyQt6-WebEngine
#   pyinstaller --noconfirm packaging/windows/fcwm-app.spec  -> dist/fcwm-app.exe
#
# Must run on Windows (PyInstaller does not cross-compile); CI does it in release.yml.
from pathlib import Path

from PyInstaller.utils.hooks import collect_data_files, collect_submodules

ROOT = Path(SPECPATH).resolve().parents[1]

# QtWebEngine needs its helper process, resources and locales next to the exe
qt_datas = collect_data_files("PyQt6", include_py_files=False)

a = Analysis(
    [str(ROOT / "packaging" / "windows" / "entry_app.py")],
    pathex=[str(ROOT)],
    # web UI and translations are found next to the modules (Path(__file__).parent / ...)
    datas=[(str(ROOT / "fcwm" / "static"), "fcwm/static"),
           (str(ROOT / "fcwm" / "locales"), "fcwm/locales")] + qt_datas,
    # the platform modules are imported lazily inside functions
    hiddenimports=collect_submodules("fcwm") + [
        "PyQt6.QtWebEngineWidgets",
        "PyQt6.QtWebEngineCore",
        "PyQt6.QtWebChannel",
    ],
    excludes=["tkinter"],
)
pyz = PYZ(a.pure)
exe = EXE(
    pyz, a.scripts, a.binaries, a.datas, [],
    name="fcwm-app",
    console=True,
    upx=False,
)
