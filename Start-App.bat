@echo off
setlocal
cd /d "%~dp0"
title Background ^& Full HD Toolkit

if exist "python312\python.exe" (
  set "PYTHON=python312\python.exe"
) else (
  where py >nul 2>nul
  if errorlevel 1 (
    echo Python 3.12 is required. Install Python 3.12, then run this file again.
    pause
    exit /b 1
  )
  if not exist ".venv\Scripts\python.exe" (
    echo Creating a Python 3.12 environment...
    py -3.12 -m venv .venv
    if errorlevel 1 (
      echo Could not create the environment. Confirm Python 3.12 is installed.
      pause
      exit /b 1
    )
  )
  set "PYTHON=.venv\Scripts\python.exe"
  if not exist ".venv\.toolkit-deps-installed" (
    echo Installing toolkit dependencies. This can take several minutes...
    "%PYTHON%" -m pip install -r requirements.txt
    if errorlevel 1 (
      echo Dependency installation failed. Check your internet connection and Python 3.12.
      pause
      exit /b 1
    )
    > ".venv\.toolkit-deps-installed" echo ready
  )
)

echo Starting Background ^& Full HD Toolkit...
echo Keep this window open while using the toolkit.
"%PYTHON%" app.py
if errorlevel 1 (
  echo.
  echo The toolkit stopped because of an error shown above.
  pause
)

