@echo off
echo Stopping Ads Statistics Dashboard (Port: 8508)...

for /f "tokens=5" %%a in ('netstat -aon ^| findstr :8508 ^| findstr LISTENING') do (
    echo Stopping PID %%a...
    taskkill /F /PID %%a /T
)

echo Done.
timeout /t 2
