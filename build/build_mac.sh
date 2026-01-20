#!/bin/bash
set -e

APP_NAME="OPCModbusGateway"
DIST="dist"
RELEASE="release"

echo "🔨 Build macOS app"
pyinstaller build/pyinstaller.spec --noconfirm

echo "📦 Create DMG"
mkdir -p $RELEASE

hdiutil create \
  -volname "$APP_NAME" \
  -srcfolder "$DIST/$APP_NAME/$APP_NAME.app" \
  -ov -format UDZO \
  "$RELEASE/$APP_NAME.dmg"

echo "✅ macOS DMG ready: $RELEASE/$APP_NAME.dmg"
