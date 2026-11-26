@echo off
setlocal
cd /d "%~dp0"
where py >nul 2>nul
if %errorlevel% equ 0 (
  py -3 launcher.py %*
) else (
  python launcher.py %*
)
if errorlevel 1 echo Setup or collection did not complete. See the message above.
pause
