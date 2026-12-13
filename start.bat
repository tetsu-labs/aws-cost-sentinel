@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
    py -3.12 -m venv .venv
    if errorlevel 1 goto fail
)
".venv\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 goto fail
".venv\Scripts\python.exe" -m streamlit run dashboard.py --server.address=127.0.0.1 --browser.gatherUsageStats=false
if errorlevel 1 goto fail
exit /b 0
:fail
echo Startup failed. Install Python 3.12 with the Windows Python launcher and check your network.
pause
exit /b 1
