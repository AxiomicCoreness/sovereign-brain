@echo off
setlocal enabledelayedexpansion

echo ===================================================
echo   Offline Local USB Staging (Zero Network)
echo ===================================================
echo.

set "SRC_DIR=%~dp0"
set "USB_DRIVE=D"
set /p USB_DRIVE="Confirm USB Drive letter [Default: D]: "
set "USB_ROOT=%USB_DRIVE%:\"
set "BACKUP_DIR=%SRC_DIR%usb_local_backup"
set "STAGE_DIR=%SRC_DIR%shimboot_extracted"

if not exist "%USB_ROOT%" (
    echo [ERROR] USB Drive %USB_ROOT% not found. Plug it in and retry.
    pause
    exit /b 1
)

echo [1/3] Backing up existing files from %USB_ROOT% to %BACKUP_DIR%...
if not exist "%BACKUP_DIR%" mkdir "%BACKUP_DIR%"
xcopy "%USB_ROOT%*" "%BACKUP_DIR%\" /E /I /H /Y >nul

echo [2/3] Extracting local shimboot_corsola.zip...
if not exist "%STAGE_DIR%" mkdir "%STAGE_DIR%"
if exist "%SRC_DIR%shimboot_corsola.zip" (
    powershell -NoProfile -Command "Expand-Archive -Path '%SRC_DIR%shimboot_corsola.zip' -DestinationPath '%STAGE_DIR%' -Force"
) else (
    echo [ERROR] shimboot_corsola.zip not found in %SRC_DIR%
    pause
    exit /b 1
)

echo.
echo ===================================================
echo   [3/3] READY FOR OFFLINE FLASH:
echo   1. Your USB files are safely backed up in:
echo      %BACKUP_DIR%
echo   2. Open Rufus or balenaEtcher on Windows.
echo   3. Select local image:
echo      %STAGE_DIR%\shimboot_corsola.bin
echo   4. Flash onto USB Drive (%USB_ROOT%).
echo   5. After flashing completes, run this script again
echo      or copy %BACKUP_DIR% back onto the USB drive.
echo ===================================================
pause
