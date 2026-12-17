@echo off
REM ZTNA Lab - Demo Mode Launcher (bypasses mode selector)
echo ===============================================
echo   ZTNA Lab - Demo Mode
echo ===============================================
echo.
echo Starting ZTNA in DEMO mode with:
echo   - 20 pre-made demo users
echo   - Auto-rotating passwords (shown on launch)
echo   - Localhost-only binding (127.0.0.1:8443)
echo   - Local demo data directory
echo.

REM Load demo configuration
set ZTNA_DEMO=1
set ZTNA_DEMO_OTP=1
set ZTNA_DATA_DIR=desktop_data_gui
set ZTNA_HOST=127.0.0.1
set ZTNA_PORT=8443
set ZTNA_DEMO_ROTATE_PASSWORDS=1
set ZTNA_SKIP_MODE_SELECTOR=1

REM Load notification settings if .env exists
if exist .env (
    echo Loading notification settings from .env...
    for /f "usebackq tokens=1,2 delims==" %%a in (".env") do (
        set %%a=%%b
    )
)

echo.
echo Demo credentials will be displayed in a popup after launch.
echo.
pause

python ztna.py gui
pause
