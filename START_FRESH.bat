@echo off
taskkill /F /IM python.exe 2>nul
timeout /t 2 >nul
cd /d "%~dp0"
for /d /r . %%d in (__pycache__) do @if exist "%%d" rd /s /q "%%d" 2>nul
del /s /q *.pyc 2>nul
python -B ztna.py
