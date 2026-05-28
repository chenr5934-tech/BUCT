@echo off
cd /d "%~dp0"
title ShiJing - Poetry Game
echo.
echo ========================================
echo       ShiJing - Poetry Interactive Game
echo ========================================
echo.

:: Find Python — try PATH first, then common locations
call :try python   && goto :found
call :try python3  && goto :found
call :try py       && goto :found

:: Fallback: search common install paths
for %%d in (
    "%LOCALAPPDATA%\Programs\Python\Python313"
    "%LOCALAPPDATA%\Programs\Python\Python312"
    "%LOCALAPPDATA%\Programs\Python\Python311"
    "%LOCALAPPDATA%\Programs\Python\Python310"
    "%LOCALAPPDATA%\Microsoft\WindowsApps"
    "%APPDATA%\uv\python\cpython-3.14.5-windows-x86_64-none"
    "C:\Python313" "C:\Python312" "C:\Python311" "C:\Python310"
) do (
    if exist "%%~d\python.exe" (
        set PYTHON=%%~d\python.exe
        goto :found
    )
)

echo [ERROR] Python not found. Install Python 3.10+
echo         https://www.python.org/downloads/
pause
exit /b 1

:found
echo [OK] Python: %PYTHON%
echo.

:: Create venv (first run only)
if not exist ".venv\Scripts\python.exe" (
    echo [1/3] Creating virtual environment...
    %PYTHON% -m venv .venv
    if errorlevel 1 (
        echo [ERROR] Failed to create venv
        pause
        exit /b 1
    )
)
echo [OK] Virtual environment ready

:: Install deps
echo [2/3] Checking dependencies...
.venv\Scripts\python.exe -c "import flask,requests,PIL" >nul 2>&1
if errorlevel 1 (
    echo        Installing dependencies ^(first run: 1-2 min^)...
    .venv\Scripts\python.exe -m pip install flask edge-tts requests Pillow jieba opencc-python-reimplemented -q --index-url https://pypi.tuna.tsinghua.edu.cn/simple
    if errorlevel 1 (
        echo        Mirror unavailable, using default...
        .venv\Scripts\python.exe -m pip install flask edge-tts requests Pillow jieba opencc-python-reimplemented -q
    )
)
echo [OK] Dependencies ready

:: Start server
echo [3/3] Starting server...
echo.
echo       Open: http://127.0.0.1:5000
echo       Press Ctrl+C to stop
echo.
start http://127.0.0.1:5000
.venv\Scripts\python.exe app.py
pause
exit /b 0

:try
%1 --version >nul 2>&1
if not errorlevel 1 (
    set PYTHON=%1
    exit /b 0
)
exit /b 1
