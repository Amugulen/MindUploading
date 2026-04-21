@echo off
setlocal
cd /d "%~dp0"

set "VENV_PY=%~dp0.venv\Scripts\python.exe"

where py >nul 2>nul
if errorlevel 1 (
    echo [MemorySave] Python Launcher ^(py^) was not found.
    echo Please install Python first, then run this file again.
    pause
    exit /b 1
)

if not exist "%VENV_PY%" (
    echo [MemorySave] Local environment not found. Creating .venv ...
    py -3 -m venv .venv
    if errorlevel 1 (
        echo [MemorySave] Failed to create .venv.
        pause
        exit /b 1
    )
)

echo [MemorySave] Running WeChat import diagnosis...
echo.
"%VENV_PY%" diagnose_wechat_import.py

echo.
echo [MemorySave] Diagnosis finished.
echo If anything shows FAIL, copy the full output and send it back.
pause
