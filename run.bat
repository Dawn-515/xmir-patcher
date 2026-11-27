@echo off
chcp 866 >NUL
SET PYTHONUNBUFFERED=TRUE

if "%~1"=="" goto menu

rem "run.bat connect6.py [args]" and "run.bat connect6 [args]" both work
set "MOD=%~1"
set "MOD=%MOD:.py=%"
python\python.exe -m xmir_patcher.%MOD% %2 %3 %4 %5 %6 %7 %8 %9
goto :EOF

:menu
python\python.exe -m xmir_patcher.menu
goto :EOF
