@echo off
setlocal
cd /d "%~dp0"
set PYTHONDONTWRITEBYTECODE=1
set "RESULTS_DIR=results-v1.0.0"
where python >nul 2>nul
if errorlevel 1 (
  echo Python was not found. Install Python 3.10 or later and select "Add Python to PATH".
  pause
  exit /b 1
)
python -c "import sys; raise SystemExit(0 if sys.version_info >= (3,10) else 1)"
if errorlevel 1 (
  echo Python 3.10 or later is required.
  python --version
  pause
  exit /b 1
)

echo Verifying the frozen v1.0.0 capstone package...
python independent_verifier.py --results .
if errorlevel 1 goto :fail

if exist "%RESULTS_DIR%" (
  echo Existing %RESULTS_DIR% found. Verifying before certified deletion...
  python independent_verifier.py --results "%RESULTS_DIR%"
  if errorlevel 1 (
    echo Refusing to delete %RESULTS_DIR% because it is not a complete certified result set.
    echo Move or inspect that directory manually, then run this file again.
    goto :fail
  )
  rmdir /s /q "%RESULTS_DIR%"
  if exist "%RESULTS_DIR%" (
    echo Could not remove the previously certified result directory.
    goto :fail
  )
)

mkdir "%RESULTS_DIR%"
if errorlevel 1 goto :fail
python seed_transport.py --output "%RESULTS_DIR%"
if errorlevel 1 goto :fail
python audit.py --results "%RESULTS_DIR%"
if errorlevel 1 goto :fail
python test_release.py
if errorlevel 1 goto :fail

echo.
echo Youvan.ai v1.0.0 completed, mutation-tested, and independently verified.
echo The ternary-seed project is frozen except for verified corrections.
echo Results are in: %CD%\%RESULTS_DIR%
pause
exit /b 0

:fail
echo.
echo Verification failed.
pause
exit /b 1
