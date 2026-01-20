#!/bin/bash
set -e

echo "🚀 Full build: macOS + Windows"

# macOS
./build/build_mac.sh

echo "⚠️ Windows build must be run on Windows machine"
echo "➡️ Run build/build_win.bat on Windows"

echo "🎉 Build pipeline finished"
