@echo off
echo ====================================
echo   NDI Virtual Remote Control Panel
echo ====================================
echo.

:: Проверка виртуального окружения
if not exist ".venv\Scripts\python.exe" (
    echo Создание виртуального окружения...
    python -m venv .venv
)

echo.
echo Запуск...
echo.
call .venv\Scripts\activate.bat
python main.py
pause
