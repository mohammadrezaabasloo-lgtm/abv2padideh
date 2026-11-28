@echo off
chcp 65001 >nul
echo PM PADIDEH PAYDAR SANAT SAKHTEMAN - Build EXE
echo Current dir: %CD%
python -m pip install -r requirements.txt
if errorlevel 1 (echo ERROR pip requirements & pause & exit /b 1)
python -m pip install pyinstaller
if errorlevel 1 (echo ERROR pip pyinstaller & pause & exit /b 1)
python -m PyInstaller --noconfirm --onefile --windowed --name "PM-PADIDEH-PAYDAR" --add-data "assets;assets" main.py
if errorlevel 1 (echo BUILD FAILED & pause & exit /b 1)
echo.
if exist "dist\PM-PADIDEH-PAYDAR.exe" (
  echo SUCCESS: %CD%\dist\PM-PADIDEH-PAYDAR.exe
  dir "dist"
) else (
  echo BUILD FAILED: dist not found
  dir
)
pause
