@echo off
setlocal DisableDelayedExpansion
"%~dp0payload\pstack-codex\rt\py\python.exe" -I -S -B -X utf8 "%~dp0setup.py" uninstall
set "RESULT=%errorlevel%"
if not "%RESULT%"=="0" echo Setup did not complete. Check the message above.
if not defined PSTACK_NO_PAUSE pause
endlocal & exit /b %RESULT%
