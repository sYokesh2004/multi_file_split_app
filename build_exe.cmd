@echo off
setlocal

REM Build FilesNest.exe without PowerShell execution policy issues
cd /d "%~dp0"

python -m pip install --upgrade pip
pip install -r requirements.txt
pip install pyinstaller

if exist dist rmdir /s /q dist
if exist build rmdir /s /q build
if exist FilesNest.spec del /q FilesNest.spec

pyinstaller --name FilesNest --onefile --noconsole --icon "static\img\FileNest_app_icon.ico" --add-data "templates;templates" --add-data "static;static" app.py

echo Build complete.
echo EXE created: dist\FilesNest.exe
echo To open the app next time, run: dist\FilesNest.exe
endlocal
