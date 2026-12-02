@echo off
title CareerOS Backend Server
cd /d "%~dp0"
echo ========================================================
echo   Starting CareerOS FastAPI Backend Server
echo   Running at http://127.0.0.1:8000
echo   Docs: http://127.0.0.1:8000/docs
echo ========================================================
if exist "%~dp0\..\.venv\Scripts\python.exe" (
    "%~dp0\..\.venv\Scripts\python.exe" -m uvicorn main:app --reload --host 127.0.0.1 --port 8000
) else (
    py -3.13 -m uvicorn main:app --reload --host 127.0.0.1 --port 8000
)
pause

