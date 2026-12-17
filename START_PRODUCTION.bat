@echo off
REM ZTNA Lab - Production Mode Launcher (bypasses mode selector)
echo ===============================================
echo   ZTNA Lab - Production Mode (Server)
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

echo Production mode configured:
echo   - Real user authentication
echo   - Network-ready
echo   - Secure key management
echo   - Full audit logging
echo.
echo WARNING: Ensure firewall rules are properly configured!
echo.
pause

REM Start production server (not GUI)
python ztna.py server
pause
