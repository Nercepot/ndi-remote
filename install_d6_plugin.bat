@echo off
REM FIFINE D6 Plugin Installer
echo ========================================
echo FIFINE D6 Stream Deck Plugin Installer
echo ========================================
echo.

REM Source and destination paths
set SOURCE=D:\python\ndi_remote\plugins\com.ndi.remote.sdPlugin
set DEST=C:\Users\admin\AppData\Roaming\HotSpot\StreamDock\plugins\com.ndi.remote.sdPlugin

echo Copying plugin files...
echo Source: %SOURCE%
echo Destination: %DEST%
echo.

REM Copy files
xcopy "%SOURCE%\*" "%DEST%\" /E /I /Y /F

echo.
echo ========================================
echo Installation complete!
echo ========================================
echo.
echo Next steps:
echo 1. Open HotSpot StreamDeck application
echo 2. Go to Plugins -> NDI
echo 3. Find "NDI Remote" and click "Install"
echo 4. Add buttons to your device
echo.
echo Or edit configuration:
echo D:\python\ndi_remote\edit_d6_config.bat
echo.
pause
