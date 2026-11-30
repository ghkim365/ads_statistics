@echo off
if "%~1"=="__wait_browser" goto wait_browser
if "%~1"=="__collect" goto collect
chcp 65001 > nul
setlocal enabledelayedexpansion
title 네이버/구글 광고 대시보드 실행 및 데이터 수집

echo ============================================================
echo  광고 대시보드 실행 (데이터 수집은 뒤에서 함께 진행)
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
if not exist "logs" mkdir "logs"

:: 2. 이미 8508 포트에서 실행 중이면 브라우저를 열고 수집만 한다
netstat -ano | findstr /C:"LISTENING" | findstr /C:":8508 " >nul
if %errorlevel% equ 0 (
    echo.
    echo 대시보드가 이미 실행 중입니다. 브라우저를 열고 데이터 수집만 진행합니다.
    start "" "http://localhost:8508"
    call :collect_steps
    goto end
)

:: 3. 대시보드 먼저 실행 (2026-11-27 순서 변경: 이전에는 수집이 끝난 뒤 실행)
::    - 포트가 열리면 브라우저를 여는 대기 작업과 데이터 수집을 백그라운드로 함께 시작
::    - 수집이 끝나면 logs\collector_done.txt 를 다시 써서, 화면 새로고침 시 새 데이터를 읽게 한다
echo.
echo [대시보드] 실행 중... 이 창을 닫으면 대시보드도 꺼집니다.
start "" /B cmd /c ""%~f0" __wait_browser"
start "" /B cmd /c ""%~f0" __collect"

python -m streamlit run app.py --server.port 8508 --server.headless true

:end
pause
exit /b

:: ---- 백그라운드: 데이터 수집 ----
:collect
call :collect_steps
exit /b

:collect_steps
echo.
echo [수집 1/2] 최근 일주일치 광고 데이터 수집 중...
python naver_ads_collector.py
if errorlevel 1 echo [경고] 광고 데이터 수집 중 오류가 발생했습니다.
echo.
echo [수집 2/2] 최근 일주일치 키워드 데이터 수집 중...
python naver_keyword_collector.py
if errorlevel 1 echo [경고] 키워드 데이터 수집 중 오류가 발생했습니다.
if not exist "logs" mkdir "logs"
echo %date% %time% > "logs\collector_done.txt"
echo.
echo [수집 완료] 대시보드 화면을 새로고침하면 새 데이터가 보입니다.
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
