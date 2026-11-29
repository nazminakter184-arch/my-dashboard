@echo off
title Superstore Dashboard Launcher
echo Checking for required libraries...
python -m pip install -r requirements.txt
echo.
echo Launching the Dashboard...
python -m streamlit run app.py
pause