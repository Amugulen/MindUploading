@echo off
setlocal
cd /d "%~dp0"

set "VENV_PY=%~dp0.venv\Scripts\python.exe"

where py >nul 2>nul
if errorlevel 1 (
    echo [MemorySave] Python Launcher ^(py^) was not found.
    echo Please install Python and enable Add Python to PATH / Python Launcher.
    pause
    exit /b 1
)

if not exist "%VENV_PY%" (
    echo [MemorySave] Local virtual environment not found. Creating .venv ...
    py -3 -m venv .venv
    if errorlevel 1 (
        echo [MemorySave] Failed to create .venv.
        pause
        exit /b 1
    )
)

"%VENV_PY%" -c "import tkinter" >nul 2>nul
if errorlevel 1 (
    echo [MemorySave] tkinter is missing, so the GUI cannot start.
    echo Please make sure a full desktop Python install is available.
    pause
    exit /b 1
)

"%VENV_PY%" -m pip --version >nul 2>nul
if errorlevel 1 (
    echo [MemorySave] pip is missing in .venv. Trying to bootstrap pip ...
    "%VENV_PY%" -m ensurepip --default-pip
    if errorlevel 1 (
        echo [MemorySave] Failed to bootstrap pip automatically.
        echo Try recreating the environment:
        echo rmdir /s /q .venv
        echo py -3 -m venv .venv
        pause
        exit /b 1
    )
)

"%VENV_PY%" -c "import yaml" >nul 2>nul
if errorlevel 1 (
    echo [MemorySave] Optional dependency pyyaml is missing.
    echo [MemorySave] The GUI will still start with default config.
)

echo [MemorySave] Starting GUI...
"%VENV_PY%" main.py gui

if errorlevel 1 (
    echo.
    echo [MemorySave] GUI failed to start.
    pause
    exit /b 1
)

endlocal
