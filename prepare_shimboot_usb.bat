@echo off
setlocal enabledelayedexpansion

echo ===================================================
echo   Chromebook Shimboot v1.3.0 USB Prep Script
echo ===================================================
echo.
echo Available prebuilt boards in Shimboot v1.3.0:
echo   coral, corsola, dedede, grunt, hana, hatch, jacuzzi, nissa, octopus, snappy
echo.
set /p BOARD="Enter your Chromebook board codename (e.g., dedede): "
set /p USB_DRIVE="Enter your USB drive letter (e.g., D): "

set "WORK_DIR=%~dp0shimboot_stage"
if not exist "%WORK_DIR%" mkdir "%WORK_DIR%"

set "ZIP_URL=https://github.com"
set "ZIP_FILE=%WORK_DIR%\shimboot_%BOARD%.zip"

echo.
echo [1/3] Downloading shimboot_%BOARD%.zip...
curl.exe -L --fail "%ZIP_URL%" -o "%ZIP_FILE%"
if errorlevel 1 (
    echo [ERROR] Download failed. Verify "%BOARD%" is one of the 10 prebuilt v1.3.0 boards.
    pause
    exit /b 1
)

echo [2/3] Extracting shimboot_%BOARD%.bin...
powershell -NoProfile -Command "Expand-Archive -Path '%ZIP_FILE%' -DestinationPath '%WORK_DIR%' -Force"
if errorlevel 1 (
    echo [ERROR] Failed to extract archive.
    pause
    exit /b 1
)

echo [3/3] Downloading MrChromebox offline scripts to %WORK_DIR%\scripts...
curl.exe -L --fail "https://github.com" -o "%WORK_DIR%\scripts-main.zip"
powershell -NoProfile -Command "Expand-Archive -Path '%WORK_DIR%\scripts-main.zip' -DestinationPath '%WORK_DIR%' -Force"

echo.
echo ===================================================
echo   READY TO FLASH:
echo   1. Open Rufus or balenaEtcher on Windows.
echo   2. Select image: %WORK_DIR%\shimboot_%BOARD%.bin
echo   3. Select target: USB Drive (%USB_DRIVE%:) and click Flash.
echo   4. After flashing, copy %WORK_DIR%\scripts-main onto (%USB_DRIVE%:).
echo ===================================================
pause
