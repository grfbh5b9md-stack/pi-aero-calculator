#!/usr/bin/env bash
# 在 macOS 上打包当前 CPU 架构（Apple Silicon 为 arm64）的独立应用。
# 依赖：PySide6-Essentials、pyinstaller，以及 assets/ 下的图标资源。
set -euo pipefail

cd "$(dirname "$0")/.."

if [ -x ".venv/bin/python" ]; then
  PY=".venv/bin/python"
else
  PY="${PYTHON:-python3}"
fi

if [ ! -f "assets/icon.icns" ] || [ ! -f "assets/icon.png" ]; then
  if command -v python3 >/dev/null 2>&1; then
    python3 scripts/generate_icon.py || true
  fi
fi

OUT_DIR="${PI_AERO_OUT:-release}"
ASSETS_DIR="$PWD/assets"
MAIN_FILE="$PWD/main.py"
STAMP="$(date +%Y%m%d_%H%M%S)"
BUILD_ROOT="build/pyinstaller_${STAMP}"
APP="$OUT_DIR/PiAeroCalculator.app"
PLIST="$APP/Contents/Info.plist"
ARCH="$(uname -m)"
ZIP="$OUT_DIR/PiAeroCalculator-macOS-${ARCH}.zip"

mkdir -p "$OUT_DIR" "$BUILD_ROOT"

# 旧产物先挪到隐藏备份目录，避免构建过程因覆盖旧目录而中断
if [ -e "$APP" ] || [ -e "$OUT_DIR/PiAeroCalculator" ]; then
  BACKUP="$OUT_DIR/.previous_${STAMP}"
  mkdir -p "$BACKUP"
  [ -e "$APP" ] && mv "$APP" "$BACKUP/"
  [ -e "$OUT_DIR/PiAeroCalculator" ] && mv "$OUT_DIR/PiAeroCalculator" "$BACKUP/"
  echo "[提示] 上一次的构建产物已移动到 $BACKUP"
fi

echo "[1/4] 使用 PyInstaller 打包 ($PY) ..."
"$PY" -m PyInstaller \
  --noconfirm \
  --clean \
  --windowed \
  --name PiAeroCalculator \
  --icon "$ASSETS_DIR/icon.icns" \
  --add-data "$ASSETS_DIR:assets" \
  --osx-bundle-identifier local.piaero.calculator \
  --hidden-import _pylong \
  --exclude-module tkinter \
  --exclude-module PySide6.QtNetwork \
  --exclude-module PySide6.QtQml \
  --exclude-module PySide6.QtQuick \
  --exclude-module PySide6.QtSql \
  --exclude-module PySide6.QtTest \
  --exclude-module PySide6.QtOpenGL \
  --exclude-module PySide6.QtPdf \
  --exclude-module PySide6.QtDBus \
  --distpath "$OUT_DIR" \
  --workpath "$BUILD_ROOT/work" \
  --specpath "$BUILD_ROOT" \
  "$MAIN_FILE"

if [ -f "$PLIST" ]; then
  echo "[2/4] 写入应用显示名称与版本信息 ..."
  /usr/libexec/PlistBuddy -c "Set :CFBundleDisplayName 圆周率计算器 · Aero π" "$PLIST" 2>/dev/null \
    || /usr/libexec/PlistBuddy -c "Add :CFBundleDisplayName string 圆周率计算器 · Aero π" "$PLIST"
  /usr/libexec/PlistBuddy -c "Set :CFBundleShortVersionString 1.0.0" "$PLIST" 2>/dev/null \
    || /usr/libexec/PlistBuddy -c "Add :CFBundleShortVersionString string 1.0.0" "$PLIST"
  /usr/libexec/PlistBuddy -c "Set :CFBundleVersion 1.0.0" "$PLIST" 2>/dev/null \
    || /usr/libexec/PlistBuddy -c "Add :CFBundleVersion string 1.0.0" "$PLIST"
  /usr/libexec/PlistBuddy -c "Set :NSHighResolutionCapable true" "$PLIST" 2>/dev/null || true

  if command -v codesign >/dev/null 2>&1; then
    echo "[3/4] Ad-hoc 签名 ..."
    codesign --force --deep --sign - "$APP" >/dev/null 2>&1 || true
    codesign --verify --deep --strict "$APP" && echo "    签名校验通过"
  fi
fi

echo "[4/4] 压缩为 zip ..."
ZIP_TMP="$BUILD_ROOT/PiAeroCalculator-macOS-${ARCH}.zip"
ditto -c -k --keepParent "$APP" "$ZIP_TMP"
mv -f "$ZIP_TMP" "$ZIP"

echo "完成："
echo "  APP: $APP"
echo "  ZIP: $ZIP"
du -sh "$APP" "$ZIP" | sed 's/^/  /'
