@echo off
REM ZTNA Lab - Production Mode (GUI Test Launcher)
echo ===============================================
echo   ZTNA Lab - Production GUI Mode
echo ===============================================
echo.
echo This launcher starts the GUI in production mode.
echo Use this for testing your production configuration locally.
echo.

REM Check if production config exists
if not exist .env.production (
    echo ERROR: Production configuration not found!
    echo.
    echo Please run setup_production.py first:
    echo   python setup_production.py
    echo.
    pause
    exit /b 1
)

echo Loading production configuration...
echo.

REM Load production environment variables
for /f "usebackq tokens=1,2 delims==" %%a in (".env.production") do (
    echo %%a | findstr /r "^#" >nul
    if errorlevel 1 (
        if not "%%a"=="" (
            set %%a=%%b
        )
    )
)

REM Override for localhost GUI testing
set ZTNA_HOST=127.0.0.1

echo Starting production GUI on localhost...
echo.
pause

python ztna.py gui
pause
