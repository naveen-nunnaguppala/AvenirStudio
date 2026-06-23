@echo off
setlocal
rem MoneyPrinter Studio launcher — double-click to open the GUI (no terminal use).
cd /d "%~dp0"
set "PY=%~dp0..\MoneyPrinterTurbo\.venv\Scripts\python.exe"
if not exist "%PY%" (
  echo [ERROR] MoneyPrinterTurbo venv not found at:
  echo   %PY%
  echo Run the MoneyPrinterTurbo setup first ^(see docs\MoneyPrinterTurbo.md^).
  pause
  exit /b 1
)
echo Starting MoneyPrinter Studio... a browser tab will open shortly.
"%PY%" -m streamlit run "%~dp0app.py" --server.headless=false --browser.gatherUsageStats=false
pause
