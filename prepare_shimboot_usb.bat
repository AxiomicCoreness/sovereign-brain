@echo off
setlocal enabledelayedexpansion

echo ===================================================
echo   Chromebook Shimboot Local USB Prep Script
echo ===================================================
echo.

:: Define the exact local file name based on your screenshot
set "LOCAL_BIN=shimboot_snappy.bin"

:: Check if the file exists in the same folder as this script
if not exist "%LOCAL_BIN%" (
    echo [ERROR] Could not find %LOCAL_BIN% in the current directory.
    echo Please make sure the .bin file is in the same folder as this script.
    pause
    exit /b 1
)

:: Verify the file size to ensure it's not a corrupted 0-byte file
for %%A in ("%LOCAL_BIN%") do set "FILE_SIZE=%%~zA"
if %FILE_SIZE% LSS 1000000 (
    echo [ERROR] %LOCAL_BIN% appears to be corrupted or too small ^(%FILE_SIZE% bytes^).
    pause
    exit /b 1
)

echo Found local file: %LOCAL_BIN% (Size: %FILE_SIZE% bytes)
echo.

:: Ask for the USB drive letter
set /p USB_DRIVE="Enter your USB drive letter (e.g., D): "

echo.
echo ===================================================
echo   READY TO FLASH:
echo   1. Open Rufus or balenaEtcher on Windows.
echo   2. Select image: %~dp0%LOCAL_BIN%
echo   3. Select target: USB Drive (%USB_DRIVE%:) and click Flash.
echo ===================================================
echo.
echo NOTE: If you need the MrChromebox scripts on the USB drive 
echo after flashing, you will need to copy them manually.
echo.
pause
