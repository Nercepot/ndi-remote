@echo off
echo ====================================
echo   NDI Virtual Remote Control Panel
echo ====================================
echo.
echo Установка зависимостей...
pip install -r requirements.txt --quiet
echo.
echo Запуск...
echo.
python main.py
pause
