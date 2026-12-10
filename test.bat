@echo off
REM Mawdoo3at - run the automatic tests on Windows.
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" call setup.bat
".venv\Scripts\python.exe" manage.py test
pause
