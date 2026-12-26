@echo off
REM FIFINE D6 Button Mapper Launcher
cd /d D:\python\ndi_remote
echo ========================================
echo FIFINE D6 Button Mapper
echo ========================================
echo.
echo Keyboard shortcuts:
echo   Alt+1..4 -> PGM 1..4
echo   Alt+5    -> CUT
echo   Alt+6..9 -> PVS 1..4
echo   Alt+0    -> FADE
echo   Ctrl+<-  -> PREV
echo   Ctrl+->  -> NEXT
echo.
echo Press Ctrl+C to stop
echo.
.venv\Scripts\python.exe fifine_mapper.py --debug
pause
