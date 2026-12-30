@echo off
setlocal
cd /d "%~dp0"

if exist ".venv\Scripts\python.exe" (
    ".venv\Scripts\python.exe" -m pytest -v %*
    goto :eof
)
if exist "..\..\kepler-x-bab11-starter\.venv\Scripts\python.exe" (
    "..\..\kepler-x-bab11-starter\.venv\Scripts\python.exe" -m pytest -v %*
    goto :eof
)
where py >nul 2>&1
if %errorlevel%==0 (
    py -3.13 -m pytest -v %*
    pause
    goto :eof
)
python -m pytest -v %*
pause
