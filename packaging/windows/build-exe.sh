#!/usr/bin/env bash
# Build dist/fcwm.exe on Linux with Wine: Windows Python + PyInstaller in a Wine prefix of its own
# (~/.cache/fcwm/wine – your ~/.wine stays untouched). On Windows, run the two commands from
# packaging/README.md instead.
#
#   packaging/windows/build-exe.sh            # -> dist/fcwm.exe
#   PYTHON_VERSION=3.13.1 packaging/windows/build-exe.sh
set -euo pipefail

ROOT=$(cd "$(dirname "$0")/../.." && pwd)
PYVER=${PYTHON_VERSION:-3.13.1}
CACHE="${XDG_CACHE_HOME:-$HOME/.cache}/fcwm"
export WINEPREFIX="${WINEPREFIX:-$CACHE/wine}"
export WINEDEBUG=-all
PY='C:\Python\python.exe'
INSTALLER="$CACHE/python-$PYVER-amd64.exe"

command -v wine >/dev/null || { echo "wine is required" >&2; exit 1; }
mkdir -p "$CACHE"

if ! wine "$PY" --version >/dev/null 2>&1; then
    echo "==> Installing Windows Python $PYVER into $WINEPREFIX"
    [ -f "$INSTALLER" ] || curl -fL --proto '=https' -o "$INSTALLER" \
        "https://www.python.org/ftp/python/$PYVER/python-$PYVER-amd64.exe"
    wine "$INSTALLER" /quiet InstallAllUsers=0 'TargetDir=C:\Python' Include_test=0 Include_tcltk=0 \
        Include_launcher=0 Shortcuts=0 AssociateFiles=0
fi

echo "==> PyInstaller"
wine "$PY" -m pip install --disable-pip-version-check -q pyyaml pyinstaller
cd "$ROOT"
wine "$PY" -m PyInstaller --noconfirm --distpath dist --workpath build/windows packaging/windows/fcwm.spec

echo "==> Smoke test"
wine dist/fcwm.exe --help >/dev/null
ls -l dist/fcwm.exe
