@echo off
cd /d "%~dp0"
echo Starting Baby Diary server...
echo.
uv run python baby-diary\main.py
pause
