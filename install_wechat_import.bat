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
    echo [MemorySave] Creating local environment ^(.venv^) ...
    py -3 -m venv .venv
    if errorlevel 1 (
        echo [MemorySave] Failed to create .venv.
        pause
        exit /b 1
    )
)

"%VENV_PY%" -m pip --version >nul 2>nul
if errorlevel 1 (
    echo [MemorySave] pip is missing in .venv. Trying to repair it ...
    "%VENV_PY%" -m ensurepip --default-pip
    if errorlevel 1 (
        echo [MemorySave] Failed to prepare pip.
        echo You can try deleting the .venv folder and run this file again.
        pause
        exit /b 1
    )
)

echo [MemorySave] Installing pywxdump ...
"%VENV_PY%" -m pip install pywxdump
if errorlevel 1 (
    echo [MemorySave] pywxdump installation failed.
    echo Please check your network connection and Python permissions, then try again.
    pause
    exit /b 1
)

echo.
echo [MemorySave] WeChat auto-import component is ready.
echo Next step:
echo 1. Open MemorySave GUI.
echo 2. Go to the WeChat Import tab.
echo 3. Click "Auto Import".
pause
endlocal
