#!/bin/bash
# Build a Tippin TTS AppImage. The image includes the Apache-2.0, MIT, and GPL-3 notices.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")" && pwd)"
SRC="$(cd "$ROOT/.." && pwd)"
WORK="$ROOT/work"
APP="$ROOT/AppDir"
PY_TGZ="$WORK/cpython.tar.gz"

mkdir -p "$WORK"
cd "$WORK"

if [[ ! -x "$WORK/python/bin/python3" ]]; then
  python3 - << 'PY'
import json, urllib.request
url = "https://api.github.com/repos/astral-sh/python-build-standalone/releases/latest"
with urllib.request.urlopen(url, timeout=60) as handle:
    release = json.load(handle)
want = "x86_64-unknown-linux-gnu-install_only.tar.gz"
match = [
    asset["browser_download_url"]
    for asset in release["assets"]
    if asset["name"].startswith("cpython-3.12.") and asset["name"].endswith(want)
]
if not match:
    raise SystemExit("no cpython 3.12 install_only asset")
open("python.url", "w").write(match[0] + "\n")
print(match[0])
PY
  curl -fL --retry 3 --retry-delay 2 -o "$PY_TGZ" "$(cat python.url)"
  rm -rf "$WORK/python"
  tar -xzf "$PY_TGZ" -C "$WORK"
fi

"$WORK/python/bin/python3" -m pip install --upgrade pip
"$WORK/python/bin/python3" -m pip install 'PySide6_Essentials==6.12.1' shiboken6 kokoro-onnx

rm -rf "$APP"
mkdir -p "$APP/usr/share/tippin-tts/licenses"
cp -a "$WORK/python" "$APP/python"
cp "$SRC/public/desktop/tippin_tts.py" "$APP/usr/share/tippin-tts/tippin_tts.py"
cp "$SRC/public/NOTICE.txt" "$APP/usr/share/tippin-tts/NOTICE"
cp -a "$SRC/public/licenses/." "$APP/usr/share/tippin-tts/licenses/"
cp "$SRC/packaging/tippin-tts.desktop" "$APP/tippin-tts.desktop"
cp "$SRC/packaging/tippin-tts.png" "$APP/tippin-tts.png"
cp "$SRC/packaging/tippin-tts.png" "$APP/usr/share/tippin-tts/tippin-tts.png"

cat > "$APP/AppRun" << 'EOF'
#!/bin/sh
HERE="$(dirname "$(readlink -f "$0")")"
PYDIR="$(echo "$HERE"/python/lib/python3.*)"
export PATH="$HERE/python/bin:$PATH"
export LD_LIBRARY_PATH="$HERE/python/lib:$PYDIR/site-packages/PySide6/Qt/lib${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
export QT_PLUGIN_PATH="$PYDIR/site-packages/PySide6/Qt/plugins"
export QT_QPA_PLATFORM_PLUGIN_PATH="$QT_PLUGIN_PATH/platforms"
exec "$HERE/python/bin/python3" "$HERE/usr/share/tippin-tts/tippin_tts.py" "$@"
EOF
chmod 755 "$APP/AppRun"

OUT="${1:-$SRC/artifacts/TippinTTS-x86_64.AppImage}"
mkdir -p "$(dirname "$OUT")"
TOOL="$WORK/appimagetool"
if [[ ! -x "$WORK/squashfs-root/AppRun" ]]; then
  curl -fL --retry 3 -o "$TOOL" \
    https://github.com/AppImage/AppImageKit/releases/download/continuous/appimagetool-x86_64.AppImage
  chmod +x "$TOOL"
  (cd "$WORK" && "$TOOL" --appimage-extract)
fi
ARCH=x86_64 "$WORK/squashfs-root/AppRun" "$APP" "$OUT"
chmod +x "$OUT"
echo "Wrote $OUT"
