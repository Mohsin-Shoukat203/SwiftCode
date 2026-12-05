@echo off
title Zentro - Courier & COD Automation Server
cd /d "%~dp0"
echo ========================================================
echo           STARTING ZENTRO LOCAL SERVER
echo ========================================================
echo.
echo Dashboard URL: http://127.0.0.1:8000
echo Simulator URL: http://127.0.0.1:8000/simulator
echo.
echo Opening browser...
start http://127.0.0.1:8000
echo.
.\venv\Scripts\python.exe run.py
pause
