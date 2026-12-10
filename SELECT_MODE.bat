@echo off
REM ===============================================
REM   ZTNA Lab - Mode Selector
REM ===============================================
cls
echo.
echo ===============================================
echo         ZTNA Lab - Mode Selector
echo ===============================================
echo.
echo Choose your operating mode:
echo.
echo [1] Demo Mode (Testing ^& Learning)
echo     - 20 pre-made test users
echo     - Auto-rotating passwords
echo     - Localhost only
echo     - Quick start, no setup
echo.
echo [2] Production Mode (Real Deployment)
echo     - Real user accounts
echo     - Network-ready
echo     - Secure configuration
echo     - Requires setup wizard
echo.
echo [3] Setup Production (First Time)
echo     - Interactive wizard
echo     - Create admin user
echo     - Configure security keys
echo     - Set up notifications
echo.
echo [4] Exit
echo.
echo ===============================================
echo.

choice /c 1234 /n /m "Select mode (1-4): "

if errorlevel 4 goto :EOF
if errorlevel 3 goto setup_production
if errorlevel 2 goto production_mode
if errorlevel 1 goto demo_mode

:demo_mode
echo.
echo Starting Demo Mode...
echo.
call START_DEMO.bat
goto :EOF

:production_mode
echo.
if not exist .env.production (
    echo ERROR: Production configuration not found!
    echo.
    echo You must run the setup wizard first.
    echo Press any key to run setup wizard now...
    pause >nul
    goto setup_production
)
echo Starting Production Mode...
echo.
call START_PRODUCTION.bat
goto :EOF

:setup_production
echo.
echo Starting Production Setup Wizard...
echo.
python setup_production.py
echo.
echo.
echo Setup complete! Press any key to return to mode selector...
pause >nul
cls
call SELECT_MODE.bat
goto :EOF
