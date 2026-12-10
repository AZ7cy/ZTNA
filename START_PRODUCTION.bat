@echo off
REM ZTNA Lab - Production Mode Launcher
echo ===============================================
echo   ZTNA Lab - Production Mode
echo ===============================================
echo.

REM Check if production config exists
if not exist .env.production (
    echo ERROR: Production configuration not found!
    echo.
    echo Please run setup_production.py first to initialize production mode:
    echo   python setup_production.py
    echo.
    pause
    exit /b 1
)

echo Loading production configuration from .env.production...
echo.

REM Load production environment variables
for /f "usebackq tokens=1,2 delims==" %%a in (".env.production") do (
    REM Skip comments and empty lines
    echo %%a | findstr /r "^#" >nul
    if errorlevel 1 (
        if not "%%a"=="" (
            set %%a=%%b
        )
    )
)

echo Production mode configured:
echo   - Real user authentication
echo   - Network-ready (bind: %ZTNA_HOST%:%ZTNA_PORT%)
echo   - Secure key management
echo   - Full audit logging
echo.
echo WARNING: Ensure firewall rules are properly configured!
echo.
pause

python ztna.py server
pause
