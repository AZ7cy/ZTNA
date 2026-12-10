@echo off
REM Load environment variables from .env file and start ZTNA GUI

setlocal enabledelayedexpansion

if not exist .env (
    echo Warning: .env file not found
    echo Using default configuration
    echo.
    goto start_ztna
)

echo Loading configuration from .env file...
echo.

REM Read and set environment variables from .env
for /f "usebackq tokens=1,* delims==" %%a in (".env") do (
    set "line=%%a"
    REM Skip comments and empty lines
    if not "!line:~0,1!"=="#" (
        if not "!line!"=="" (
            set "%%a=%%b"
        )
    )
)

:start_ztna
echo Starting ZTNA GUI with loaded configuration...
echo.

START_ZTNA_GUI.bat
