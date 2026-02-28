@echo off
echo === Building GritBoxOPS DupeSweep portable .exe ===
echo.

:: Check for PyInstaller
pip show pyinstaller >nul 2>&1
if %errorlevel% neq 0 (
    echo Installing PyInstaller...
    pip install pyinstaller
)

echo.
echo Building single-file .exe ...
pyinstaller --onefile --windowed --name "GritBoxOPS-DupeSweep" --icon=gritboxops.ico dupefinder.py

echo.
echo ============================================
echo  Done!  Your portable exe is at:
echo    dist\GritBoxOPS-DupeSweep.exe
echo.
echo  It's a single file. Copy it anywhere.
echo  GritBoxOPS
echo ============================================
pause
