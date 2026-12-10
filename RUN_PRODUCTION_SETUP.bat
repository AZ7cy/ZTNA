@echo off
REM Quick launcher for production setup wizard
echo.
echo ===============================================
echo   ZTNA Lab - Production Setup Wizard
echo ===============================================
echo.
echo This wizard will help you set up ZTNA for production use.
echo.
echo What you'll configure:
echo   1. First admin user (username, password, email)
echo   2. Production security keys (auto-generated)
echo   3. Email notifications (optional - SMTP)
echo   4. SMS alerts (optional - Twilio)
echo   5. Webhook alerts (optional - Slack/Teams/Discord)
echo   6. Network configuration
echo.
echo The process takes about 5 minutes.
echo.
pause

python setup_production.py

echo.
echo.
if errorlevel 1 (
    echo Setup encountered an error.
    echo Check the error message above for details.
) else (
    echo Setup completed successfully!
    echo.
    echo Next steps:
    echo   1. Set up your authenticator app with the TOTP secret shown above
    echo   2. Run START_PRODUCTION_GUI.bat to test locally
    echo   3. Run START_PRODUCTION.bat to deploy the server
)

echo.
pause
