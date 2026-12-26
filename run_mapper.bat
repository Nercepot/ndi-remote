@echo off
REM FIFINE D6 Button Mapper Launcher
cd /d D:\python\ndi_remote
echo ========================================
echo FIFINE D6 Button Mapper
echo ========================================
echo.
echo Keyboard shortcuts:
echo   L-Alt+1..4 -> PGM 1..4
echo   L-Alt+5    -> CUT
echo   L-Alt+6..9 -> PVS 1..4
echo   L-Alt+0    -> FADE
echo   Ctrl+<-  -> PREV
echo   Ctrl+->  -> NEXT
echo.
echo Press Ctrl+C to stop
echo.
call ".venv\Scripts\python.exe" fifine_mapper.py
pause
