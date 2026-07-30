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
    echo [VENV] Activating: %USER_ENV%
    call "%ROOT_DIR%\%USER_ENV%\Scripts\activate"
) else (
    echo [INFO] VENV not found. Running with global environment.
)

:: 2. Run Streamlit
echo Starting Ads Statistics Dashboard on port 8508...
python -m streamlit run dashboard.py --server.port 8508
pause
