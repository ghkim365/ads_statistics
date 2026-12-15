@echo off
setlocal enabledelayedexpansion

:: Order (2026-11-27): start the dashboard first, then collect data in the background.
:: When collection finishes, logs\collector_done.txt is rewritten; app.py sees the new time
:: and reloads the Google Sheets data on the next screen refresh (no 10-minute cache wait).

:: 1. Virtual Environment Setup
set "USER_ENV="
cd /d "%~dp0"
set "ROOT_DIR=E:\Antigravity"

if exist "%ROOT_DIR%\.venv_Administrator\Scripts\activate.bat" (
    set "USER_ENV=.venv_Administrator"
) else if exist "%ROOT_DIR%\.venv_GHKIM\Scripts\activate.bat" (
    set "USER_ENV=.venv_GHKIM"
) else if exist "%ROOT_DIR%\.venv_%USERNAME%\Scripts\activate.bat" (
    set "USER_ENV=.venv_%USERNAME%"
)

if not "%USER_ENV%"=="" (
    set "VIRTUAL_ENV=%ROOT_DIR%\%USER_ENV%" & set "PATH=%ROOT_DIR%\%USER_ENV%\Scripts;%PATH%"
)

if not exist "logs" mkdir "logs"
set "PYTHONIOENCODING=utf-8"

:: 2. If the dashboard is already running, just open the browser
netstat -ano | findstr /C:"LISTENING" | findstr /C:":8508 " >nul
if %errorlevel% equ 0 goto port_opened

:: 3. Run Streamlit (headless)
start "" /B python -m streamlit run app.py --server.headless true --server.port 8508

:: Wait up to 15 seconds for port 8508 to open
set "max_wait=15"
set "wait_count=0"
:check_port
netstat -ano | findstr /C:"LISTENING" | findstr /C:":8508 " >nul
if %errorlevel% equ 0 goto port_opened
set /a wait_count+=1
if %wait_count% geq %max_wait% goto port_opened
ping 127.0.0.1 -n 2 >nul
goto check_port

:port_opened
:: /autostart (logon scheduled task "ads_dashboard_autostart"): don't pop up a browser
if /i not "%~1"=="/autostart" start "" "http://localhost:8508"

:: 3-1. Keep the Cafe24 refresh token alive (it expires after 2 weeks unused) - log: logs\cafe24_refresh.log
python cafe24_token_refresh.py >> "logs\cafe24_refresh.log" 2>&1

:: 4. Collect recent ads data after the dashboard is up (output saved to logs\collector_last_run.log)
echo ===== %date% %time% ===== > "logs\collector_last_run.log"
python naver_ads_collector.py >> "logs\collector_last_run.log" 2>&1
python naver_keyword_collector.py >> "logs\collector_last_run.log" 2>&1

:: 5. Mark collection finished -> app.py reloads sheet data on the next refresh
echo %date% %time% > "logs\collector_done.txt"
