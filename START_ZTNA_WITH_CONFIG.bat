@echo off
setlocal
cd /d "%~dp0"

echo ================================================================
echo ZTNA - Loading configuration from .env file
echo ================================================================
echo.

REM Check if .env exists
if not exist .env (
    echo WARNING: .env file not found!
    echo.
    echo The system will work in demo mode without SMS/Email alerts.
    echo To enable alerts, create a .env file with your credentials.
    echo See .env.example for template.
    echo.
    pause
)

REM Load environment variables from .env
if exist .env (
    echo Loading configuration from .env...
    for /f "usebackq tokens=1,2 delims==" %%a in (".env") do (
        set "line=%%a"
        REM Skip comments (lines starting with #)
        if not "!line:~0,1!"=="#" (
            if not "%%a"=="" (
                set "%%a=%%b"
            )
        )
    )
    echo Configuration loaded successfully!
    echo.
)

REM Set demo defaults if not in .env
set "ZTNA_DEMO=1"
set "ZTNA_DEMO_OTP=1"

echo Starting ZTNA GUI...
echo SMS alerts will be sent to: %ZTNA_ALERT_PHONES%
echo.

where python >nul 2>nul
if %errorlevel%==0 (
  python ztna.py gui
) else (
  py -3 ztna.py gui
)

if errorlevel 1 (
  echo.
  echo ZTNA exited with an error.
  echo.
  pause
)

endlocal
