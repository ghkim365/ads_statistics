@echo off
chcp 65001 >nul
title ads_statistics Cloudflare Tunnel (localhost:8508)
REM 대시보드(8508)를 외부 주소로 연결하는 터널 창. 이 창을 닫으면 외부 접속만 끊김.
REM 설정 파일: %USERPROFILE%\.cloudflared\ads-dashboard.yml (n8n config.yml과 별개)

set "CF=C:\Program Files (x86)\cloudflared\cloudflared.exe"
set "CFG=%USERPROFILE%\.cloudflared\ads-dashboard.yml"

if not exist "%CF%" (
    echo [오류] cloudflared가 없습니다: "%CF%"
    pause & exit /b 1
)
if not exist "%CFG%" (
    echo [오류] 설정 파일이 없습니다: "%CFG%"
    pause & exit /b 1
)
findstr /C:"<TUNNEL_UUID>" /C:"<HOSTNAME>" "%CFG%" >nul && (
    echo [오류] ads-dashboard.yml에 아직 채우지 않은 값이 있습니다 ^(TUNNEL_UUID / HOSTNAME^)
    pause & exit /b 1
)

"%CF%" tunnel --no-autoupdate --config "%CFG%" run
pause
