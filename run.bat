@echo off
chcp 866 >NUL
set PYTHONUNBUFFERED=TRUE

rem -- interpreter: project .venv; bootstrap it on first run (uv preferred)
set "PY=.venv\Scripts\python.exe"
if exist "%PY%" goto havepy

where uv >NUL 2>NUL
if not errorlevel 1 (
  uv sync || exit /b 1
  goto havepy
)

echo XMiR: bootstrapping .venv via system Python...
py -3 -m venv .venv 2>NUL
if errorlevel 1 python -m venv .venv
if not exist "%PY%" (
  echo ERROR: XMiR: cannot create venv. Install Python 3.8+ or uv.
  exit /b 1
)
"%PY%" -m pip install --quiet -e . || (echo ERROR: XMiR: dependency install failed. & exit /b 1)

:havepy
if "%~1"=="" goto menu

rem -- "run.bat connect6.py [args]" and "run.bat connect6 [args]" both work
set "MOD=%~1"
set "MOD=%MOD:.py=%"
"%PY%" -m xmir_patcher.%MOD% %2 %3 %4 %5 %6 %7 %8 %9
goto :EOF

:menu
"%PY%" -m xmir_patcher.menu
goto :EOF
