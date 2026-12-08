@echo off
if not exist "%~dp0.venv\Scripts\pythonw.exe" (
    echo Luma's project Python environment could not be found.
    pause
    exit /b 1
)
"%~dp0.venv\Scripts\pythonw.exe" -B "%~dp0packaging\package_ui.py"
