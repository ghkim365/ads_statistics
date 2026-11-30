@echo off
if "%~1"=="__wait_browser" goto wait_browser
chcp 65001 > nul
setlocal enabledelayedexpansion
title 네이버/구글 광고 데이터 수집 및 대시보드 실행

echo ============================================================
echo  광고 데이터 수집 및 대시보드 자동 동기화 시작
echo ============================================================

cd /d "%~dp0"
set "ROOT_DIR=%~dp0.."

:: 1. 가상환경 활성화 (run_ads_dashboard_hidden.bat 과 동일한 우선순위)
set "USER_ENV="
if exist "%ROOT_DIR%\.venv_Administrator\Scripts\activate.bat" (
    set "USER_ENV=.venv_Administrator"
) else if exist "%ROOT_DIR%\.venv_GHKIM\Scripts\activate.bat" (
    set "USER_ENV=.venv_GHKIM"
) else if exist "%ROOT_DIR%\.venv_%USERNAME%\Scripts\activate.bat" (
    set "USER_ENV=.venv_%USERNAME%"
)

if not "%USER_ENV%"=="" (
    echo [VENV] 활성화: %USER_ENV%
    set "VIRTUAL_ENV=%ROOT_DIR%\%USER_ENV%" & set "PATH=%ROOT_DIR%\%USER_ENV%\Scripts;%PATH%"
) else (
    echo [경고] 가상환경을 찾지 못했습니다. 전역 Python으로 실행합니다.
)

echo.
echo [1/3] 최근 일주일치 광고 데이터 자동 수집 중...
python naver_ads_collector.py
if errorlevel 1 echo [경고] 광고 데이터 수집 중 오류가 발생했습니다. 대시보드는 계속 실행합니다.

echo.
echo [2/3] 최근 일주일치 키워드 데이터 자동 수집 중...
python naver_keyword_collector.py
if errorlevel 1 echo [경고] 키워드 데이터 수집 중 오류가 발생했습니다. 대시보드는 계속 실행합니다.

echo.
echo [3/3] 대시보드 실행 중...

:: 이미 8508 포트에서 실행 중이면 브라우저만 연다
netstat -ano | findstr /C:"LISTENING" | findstr /C:":8508 " >nul
if %errorlevel% equ 0 (
    echo 대시보드가 이미 실행 중입니다. 브라우저만 엽니다.
    start "" "http://localhost:8508"
    goto end
)

:: 포트가 열리면(최대 15초) 브라우저를 여는 대기 작업을 백그라운드로 실행
start "" /B cmd /c ""%~f0" __wait_browser"

python -m streamlit run dashboard.py --server.port 8508 --server.headless true

:end
pause
exit /b

:: ---- 백그라운드: 8508 포트가 열릴 때까지 기다렸다가 브라우저 열기 ----
:wait_browser
set "wait_count=0"
:check_port
netstat -ano | findstr /C:"LISTENING" | findstr /C:":8508 " >nul
if %errorlevel% equ 0 goto open_browser
set /a wait_count+=1
if %wait_count% geq 15 goto open_browser
ping 127.0.0.1 -n 2 >nul
goto check_port
:open_browser
start "" "http://localhost:8508"
exit /b
