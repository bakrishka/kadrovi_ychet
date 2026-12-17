@echo off
chcp 65001 >nul
cd /d "%~dp0"
title Кадровый учёт

where py >nul 2>&1
if %errorlevel%==0 (
    py -3 app.py --open
    goto :end
)

where python >nul 2>&1
if %errorlevel%==0 (
    python app.py --open
    goto :end
)

echo.
echo [Ошибка] Python 3 не найден на компьютере.
echo Установите Python 3 с сайта https://www.python.org/downloads/
echo (при установке отметьте галочку "Add Python to PATH").
echo.
pause

:end
if %errorlevel% neq 0 pause
