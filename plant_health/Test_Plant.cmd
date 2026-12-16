@echo off
cd /d "%~dp0"
".venv\Scripts\python.exe" src\tester.py
if errorlevel 1 pause
