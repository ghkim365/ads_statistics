@echo off
setlocal enabledelayedexpansion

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

:: 2. Collect recent ads data (hidden: output saved to logs\collector_last_run.log)
if not exist "logs" mkdir "logs"
set "PYTHONIOENCODING=utf-8"
echo ===== %date% %time% ===== > "logs\collector_last_run.log"
python naver_ads_collector.py >> "logs\collector_last_run.log" 2>&1
python naver_keyword_collector.py >> "logs\collector_last_run.log" 2>&1

:: 3. If the dashboard is already running, just open the browser
netstat -ano | findstr /C:"LISTENING" | findstr /C:":8508 " >nul
if %errorlevel% equ 0 goto port_opened

:: 4. Run Streamlit (Headless mode and auto browser connect)
start "" /B python -m streamlit run dashboard.py --server.headless true --server.port 8508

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
start "" "http://localhost:8508"
