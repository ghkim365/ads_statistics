@echo off
setlocal enabledelayedexpansion

:: 1. Virtual Environment Setup
set "USER_ENV="
cd /d "%~dp0"
set "ROOT_DIR=D:\Antigravity"

if exist "%ROOT_DIR%\.venv_Administrator\Scripts\activate" (
    set "USER_ENV=.venv_Administrator"
) else if exist "%ROOT_DIR%\.venv_GHKIM\Scripts\activate" (
    set "USER_ENV=.venv_GHKIM"
) else if exist "%ROOT_DIR%\.venv_%USERNAME%\Scripts\activate" (
    set "USER_ENV=.venv_%USERNAME%"
)

if not "%USER_ENV%"=="" (
    call "%ROOT_DIR%\%USER_ENV%\Scripts\activate"
)

:: 2. Run Streamlit (Headless mode and auto browser connect)
start "" /B python -m streamlit run dashboard.py --server.headless true --server.port 8508

:: Wait up to 15 seconds for port 8508 to open
set "max_wait=15"
set "wait_count=0"
:check_port
netstat -ano | find "LISTENING" | find ":8508 " >nul
if %errorlevel% equ 0 goto port_opened
set /a wait_count+=1
if %wait_count% geq %max_wait% goto port_opened
ping 127.0.0.1 -n 2 >nul
goto check_port

:port_opened
start "" "http://localhost:8508"
