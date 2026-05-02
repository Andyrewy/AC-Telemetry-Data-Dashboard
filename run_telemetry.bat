@echo off
title Andrew's AC Telemetry Launcher
echo ==========================================
echo    STARTING ASSETTO CORSA DASHBOARD
echo ==========================================
echo.

:: Step 1: Check for and install necessary libraries
echo [1/2] Checking Python libraries...
pip install -r requirements.txt

echo.
:: Step 2: Run the actual dashboard code
echo [2/2] Launching Streamlit Dashboard...
echo.
streamlit run dashboard.py

:: Keeps the window open if something goes wrong
echo.
echo Dashboard session ended.
pause