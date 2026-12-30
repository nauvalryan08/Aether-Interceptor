@echo off
setlocal
cd /d "%~dp0"

if exist ".venv\Scripts\python.exe" (
    ".venv\Scripts\python.exe" main.py %*
    goto :eof
)
if exist "..\..\kepler-x-bab11-starter\.venv\Scripts\python.exe" (
    "..\..\kepler-x-bab11-starter\.venv\Scripts\python.exe" main.py %*
    goto :eof
)
where py >nul 2>&1
if %errorlevel%==0 (
    py -3.13 main.py %*
    goto :eof
)
python main.py %*
