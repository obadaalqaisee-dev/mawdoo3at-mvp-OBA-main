@echo off
REM Mawdoo3at - one-time setup on Windows. Double-click this file.
setlocal
cd /d "%~dp0"

set "PY="
where py >nul 2>nul && set "PY=py -3"
if not defined PY (
  where python >nul 2>nul && set "PY=python"
)
if not defined PY goto :nopython

%PY% -c "import sys; sys.exit(0 if sys.version_info >= (3, 10) else 1)"
if errorlevel 1 goto :nopython

if exist ".venv\Scripts\python.exe" (
  ".venv\Scripts\python.exe" -m pip --version >nul 2>nul
  if errorlevel 1 (
    echo The virtual environment in .venv is broken. Creating it again ...
    rmdir /s /q ".venv"
  )
)

if not exist ".venv\Scripts\python.exe" (
  echo Creating the virtual environment in .venv ...
  %PY% -m venv .venv
  if errorlevel 1 goto :error
)

".venv\Scripts\python.exe" -m pip --version >nul 2>nul
if errorlevel 1 (
  echo Repairing pip ...
  ".venv\Scripts\python.exe" -m ensurepip --upgrade
  if errorlevel 1 goto :error
)

echo Installing the requirements ...
".venv\Scripts\python.exe" -m pip install --disable-pip-version-check -r requirements.txt
if errorlevel 1 goto :error

echo Creating the database ...
".venv\Scripts\python.exe" manage.py migrate --noinput
if errorlevel 1 goto :error
".venv\Scripts\python.exe" manage.py first_user
if errorlevel 1 goto :error

echo.
echo Setup finished. Now double-click run.bat to start the app.
pause
exit /b 0

:nopython
echo.
echo Python 3.10 or newer was not found.
echo Install it from https://www.python.org/downloads/ and tick "Add python.exe to PATH",
echo then double-click setup.bat again.
pause
exit /b 1

:error
echo.
echo Setup failed. Read the message above, fix it, and double-click setup.bat again.
echo Tip: if the folder is inside OneDrive, move it to a normal folder such as C:\mawdoo3at,
echo delete the .venv folder, and run setup.bat again.
pause
exit /b 1
