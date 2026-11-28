@echo off
chcp 65001 >nul
cd /d "%~dp0"
set PY=python
where python >nul 2>nul || set PY=py
%PY% -c "import pptx" 2>nul || (echo Installing python-pptx... & %PY% -m pip install python-pptx)
%PY% demo.py
echo.
pause
