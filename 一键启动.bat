@echo off
setlocal

title AI Novel To Script - Launcher
cd /d "%~dp0"
set PORT=8765

echo.
echo ================================================
echo   AI Novel To Script - Web Launcher
echo ================================================
echo.
echo Project directory: %cd%
echo.

where python >nul 2>nul
if errorlevel 1 (
  echo [ERROR] Python was not found.
  echo Please install Python 3.9 or newer and add it to PATH.
  echo.
  pause
  exit /b 1
)

python -c "import sys; raise SystemExit(0 if sys.version_info >= (3, 9) else 1)" >nul 2>nul
if errorlevel 1 (
  echo [ERROR] Python version is too old.
  python --version
  echo Please use Python 3.9 or newer.
  echo.
  pause
  exit /b 1
)

echo [1/3] Installing or checking dependencies...
python -m pip install -e ".[web,deepseek]"
if errorlevel 1 (
  echo.
  echo [ERROR] Dependency installation failed.
  echo Please check your network, pip source, or Python environment.
  echo.
  pause
  exit /b 1
)

echo.
echo [2/3] Checking port %PORT%...
netstat -ano | findstr /R /C:":%PORT% .*LISTENING" >nul 2>nul
if not errorlevel 1 (
  echo Port %PORT% is already in use. The web server may already be running.
  echo Opening browser: http://127.0.0.1:%PORT%
  start "" "http://127.0.0.1:%PORT%"
  echo.
  pause
  exit /b 0
)

echo [2/3] Starting web server...
echo URL: http://127.0.0.1:%PORT%
echo.
echo [3/3] Running. Close this window to stop the server.
echo.

python run_web.py

echo.
echo Server stopped.
pause
