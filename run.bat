@echo off
REM Mawdoo3at - start the app on Windows. Double-click this file.
setlocal
cd /d "%~dp0"

if not exist ".venv\Scripts\python.exe" (
  echo First run: setting up ...
  call setup.bat
  if not exist ".venv\Scripts\python.exe" exit /b 1
)

REM Optional: read settings such as BUILT_IN_FORGE_API_URL and BUILT_IN_FORGE_API_KEY from .env
if exist ".env" (
  for /f "usebackq eol=# tokens=1,* delims==" %%A in (".env") do set "%%A=%%B"
)

if not defined PORT set "PORT=8000"

".venv\Scripts\python.exe" manage.py migrate --noinput
if errorlevel 1 goto :error

echo.
echo Mawdoo3at is starting at http://127.0.0.1:%PORT%/
echo Keep this window open. Press Ctrl+C to stop.
echo.
start "" cmd /c "timeout /t 3 /nobreak >nul & start http://127.0.0.1:%PORT%/"
".venv\Scripts\python.exe" manage.py runserver 127.0.0.1:%PORT%
exit /b 0

:error
echo.
echo The app could not start. Read the message above.
pause
exit /b 1
