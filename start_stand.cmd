@echo off
setlocal
cd /d "%~dp0"
set "PYTHONPATH=%CD%\engine"
set "PYTHONUTF8=1"
where python >nul 2>nul || (echo Python 3.12 or 3.13 required. & pause & exit /b 1)
python -c "import pydantic" || (echo Install requirements-prototype.txt before starting. & pause & exit /b 1)
python -m tribolab.local_app
if errorlevel 1 pause
