@echo off
:: AI Tech Repairer Agent Installer (Windows)

echo 🔧 Installing AI Tech Repairer Agent...
echo.

:: Check for Python
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo ❌ Python not found. Please install Python from python.org
    pause
    exit /b 1
)

:: Install required packages
pip install requests pillow mss tkinter

:: Copy files to Program Files
set INSTALL_DIR=%PROGRAMFILES%\AIRepairAgent
if not exist "%INSTALL_DIR%" mkdir "%INSTALL_DIR%"
xcopy /E /Y . "%INSTALL_DIR%"

echo ✅ Installed to: %INSTALL_DIR%
echo 🚀 Starting agent...

:: Start agent
cd "%INSTALL_DIR%"
start /B python agent_listener.py

echo.
echo Keep this window open during the repair session.
pause