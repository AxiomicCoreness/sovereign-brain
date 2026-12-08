@echo off
setlocal enabledelayedexpansion

echo ===================================================
echo   Offline Local USB Staging (Zero Network)
echo   Chromebook Shimboot Local USB Prep Script
echo ===================================================
echo.

:: Set directories
set "SRC_DIR=%~dp0"
set "BACKUP_DIR=%SRC_DIR%usb_local_backup"
set "LOCAL_BIN=shimboot_snappy.bin"

:: Verify the .bin file exists first
if not exist "%LOCAL_BIN%" (
    echo [ERROR] Could not find %LOCAL_BIN% in the current directory.
    echo Please make sure the .bin file is in the same folder as this script.
    pause
    exit /b 1
)

:: Verify the file size is large enough to be valid
for %%A in ("%LOCAL_BIN%") do set "FILE_SIZE=%%~zA"
if !FILE_SIZE! LSS 1000000 (
    echo [ERROR] %LOCAL_BIN% appears to be corrupted or too small ^(!FILE_SIZE! bytes^).
    pause
    exit /b 1
)
echo Found local image: %LOCAL_BIN% (Size: !FILE_SIZE! bytes)
echo.

:: Ask for USB drive letter (Only once)
set "USB_DRIVE=D"
set /p USB_DRIVE="Confirm USB Drive letter [Default: D]: "
set "USB_ROOT=%USB_DRIVE%:\"

:: Check if the USB drive is plugged in
if not exist "%USB_ROOT%" (
    echo [ERROR] USB Drive %USB_ROOT% not found. Plug it in and retry.
    pause
    exit /b 1
)

echo.
echo [1/2] Backing up existing files from %USB_ROOT% to %BACKUP_DIR%...
if not exist "%BACKUP_DIR%" mkdir "%BACKUP_DIR%"
xcopy "%USB_ROOT%*" "%BACKUP_DIR%\" /E /I /H /Y >nul
echo Backup complete.

echo.
echo [2/2] Preparing for flash...
echo ===================================================
echo   READY FOR OFFLINE FLASH:
echo   1. Your USB files are safely backed up in:
echo      %BACKUP_DIR%
echo   2. Open Rufus or balenaEtcher on Windows.
echo   3. Select local image:
echo      %SRC_DIR%%LOCAL_BIN%
echo   4. Flash onto USB Drive (%USB_ROOT%).
echo   5. After flashing completes, run this script again
echo      or copy %BACKUP_DIR% back onto the USB drive.
echo ===================================================
echo.
echo NOTE: If you need the MrChromebox scripts on the USB drive 
echo after flashing, you will need to copy them manually from your backup.
echo.
pause
