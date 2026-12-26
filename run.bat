@echo off
REM =========================================================
REM NDI Broadcast Panel — Launcher
REM =========================================================

cd /d "%~dp0"

echo.
echo ============================================================
echo    NDI Broadcast Panel (vMix Style)
echo ============================================================
echo.
echo    1. Run NDI Panel (main app)
echo    2. Run FIFINE Mapper v2 (L-Alt+1-9 hotkeys)
echo    3. Run Both (Panel + Mapper)
echo    4. Test Video Accelerator
echo    5. Test FIFINE Controller
echo    6. Install Dependencies
echo    0. Exit
echo.
echo ============================================================

choice /c 1234560 /n /m "Choose option (0-6): "
if errorlevel 8 goto :install_deps
if errorlevel 7 goto :test_fifine
if errorlevel 6 goto :test_accel
if errorlevel 5 goto :both
if errorlevel 4 goto :mapper
if errorlevel 3 goto :panel
if errorlevel 2 goto :exit

:panel
echo.
echo [INFO] Starting NDI Panel...
echo.
call ".venv\Scripts\python.exe" main.py
goto :menu

:mapper
echo.
echo [INFO] Starting FIFINE Mapper v2...
echo.
call ".venv\Scripts\python.exe" fifine_mapper_v2.py
goto :menu

:both
echo.
echo [INFO] Starting NDI Panel and FIFINE Mapper...
echo.
start /min cmd /c "call ".venv\Scripts\python.exe" main.py"
timeout /t 3 /nobreak >nul
start /min cmd /c "call ".venv\Scripts\python.exe" fifine_mapper_v2.py"
echo [INFO] Both applications started in background.
echo.
pause
goto :menu

:test_accel
echo.
echo [INFO] Testing Video Accelerator...
echo.
call ".venv\Scripts\python.exe" test_accelerator.py
echo.
pause
goto :menu

:test_fifine
echo.
echo [INFO] Testing FIFINE Controller...
echo.
call ".venv\Scripts\python.exe" test_fifine_fix.py
echo.
pause
goto :menu

:install_deps
echo.
echo [INFO] Installing dependencies...
echo.
call ".venv\Scripts\python.exe" -m pip install -r requirements.txt
echo.
echo [INFO] Also installing GPU accelerators (optional)...
call ".venv\Scripts\python.exe" -m pip install pycuda pyopencl
echo.
pause
goto :menu

:exit
echo.
echo [INFO] Exiting.
echo.
exit /b 0

:menu
echo.
echo Press any key to return to menu...
pause >nul
cls
goto :menu
