@echo off
REM ZTNA Lab - Production Mode GUI (bypasses mode selector)
echo ===============================================
echo   ZTNA Lab - Production Mode GUI
echo ===============================================
echo.
echo Starting ZTNA in PRODUCTION mode GUI with:
echo   - Real user accounts from production_data/
echo   - Secure password hashing
echo   - Full audit logging
echo   - Manager console enabled
echo.
echo Manager Console Credentials:
echo   ZTNA_MANAGER_USER and ZTNA_MANAGER_PASSWORD from your local .env.production
echo.
echo.
pause

REM Force production mode - skip mode selector
set ZTNA_DEMO=0
set ZTNA_DEMO_OTP=0
set ZTNA_DATA_DIR=production_data
set ZTNA_HOST=0.0.0.0
set ZTNA_PORT=8443
set ZTNA_SKIP_MODE_SELECTOR=1

python ztna.py gui
pause
