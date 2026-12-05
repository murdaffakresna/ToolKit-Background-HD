@echo off
setlocal
cd /d "%~dp0"
title Background ^& Full HD Toolkit
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0Start-App.ps1"
pause
