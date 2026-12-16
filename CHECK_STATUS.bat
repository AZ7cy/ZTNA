@echo off
echo ========================================
echo ZTNA System Status Check
echo ========================================
echo.

echo Checking .env.production...
findstr /C:"ZTNA_DEMO" .env.production
echo.

echo Checking Python cache...
if exist "ztna_lab\__pycache__" (
    echo [WARNING] Python cache exists - may be using old code
    echo Location: ztna_lab\__pycache__
    echo.
    echo Delete it? (Y/N)
    choice /C YN /N
    if errorlevel 2 goto skip_delete
    if errorlevel 1 goto delete_cache
    :delete_cache
    rmdir /s /q ztna_lab\__pycache__
    echo [OK] Cache deleted
    goto after_cache
    :skip_delete
    echo [SKIPPED] Cache not deleted
    :after_cache
) else (
    echo [OK] No Python cache found
)
echo.

echo Checking if running in demo or production mode...
echo Look for ZTNA_DEMO value above:
echo   ZTNA_DEMO=0  = Production Mode (face recognition enabled)
echo   ZTNA_DEMO=1  = Demo Mode (face recognition disabled)
echo.

echo ========================================
echo Recommendations:
echo ========================================
echo 1. Make sure ZTNA_DEMO=0 in .env.production
echo 2. Delete Python cache: rmdir /s /q ztna_lab\__pycache__
echo 3. Restart the application
echo.

pause
