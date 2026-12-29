@echo off
chcp 65001 >nul
setlocal
cd /d "%~dp0\.."

if exist ".venv\Scripts\python.exe" (
  set "PY=.venv\Scripts\python.exe"
) else (
  set "PY=python"
)

if not exist "release" mkdir "release"

echo [1/2] Building PiAeroCalculator.exe with PyInstaller ...
"%PY%" -m PyInstaller ^
  --noconfirm ^
  --clean ^
  --windowed ^
  --name PiAeroCalculator ^
  --icon "%CD%\assets\icon.ico" ^
  --add-data "%CD%\assets;assets" ^
  --hidden-import _pylong ^
  --exclude-module tkinter ^
  --distpath "%CD%\release" ^
  --workpath "%CD%\build\pyinstaller_win" ^
  "%CD%\main.py"
if errorlevel 1 (
  echo Build failed.
  exit /b 1
)

echo [2/2] Done.
echo Output: release\PiAeroCalculator\PiAeroCalculator.exe
echo Run it by double-clicking PiAeroCalculator.exe, or run "release\PiAeroCalculator\PiAeroCalculator.exe --self-test" to verify.
endlocal
