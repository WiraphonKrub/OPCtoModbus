@echo off
echo 🔨 Build Windows exe
pyinstaller build\pyinstaller.spec --noconfirm

echo 📦 Build installer
"C:\Program Files (x86)\Inno Setup 6\ISCC.exe" build\inno_setup.iss

echo ✅ Windows Setup ready in release\
pause
