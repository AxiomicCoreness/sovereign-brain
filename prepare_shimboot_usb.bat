@echo off
setlocal enabledelayedexpansion
:: Ensure the script runs as Administrator
net session >nul 2>&1
if %errorLevel% neq 0 (
    echo [ERROR] This script must be run as Administrator.
    echo Please right-click the .bat file and select "Run as administrator".
    pause
    exit /b 1
)

echo ===================================================
echo   Chromebook Shimboot Local USB Direct Writer
echo ===================================================
echo.

set "LOCAL_BIN=shimboot_snappy.bin"

if not exist "%LOCAL_BIN%" (
    echo [ERROR] Could not find %LOCAL_BIN% in the current directory.
    pause
    exit /b 1
)

for %%A in ("%LOCAL_BIN%") do set "FILE_SIZE=%%~zA"
echo Found local file: %LOCAL_BIN% (Size: %FILE_SIZE% bytes)
echo.

set /p USB_DRIVE="Enter your USB drive letter (e.g., D): "

:: Strip the colon if the user typed it
set "USB_DRIVE=%USB_DRIVE::=%"

echo.
echo [WARNING] This will ERASE ALL DATA on drive %USB_DRIVE%:.
echo The script will now write the image directly to the physical disk.
pause

:: Use PowerShell to write the raw image to the physical drive
powershell -NoProfile -ExecutionPolicy Bypass -Command ^
  "$driveLetter = '%USB_DRIVE%';" ^
  "$imagePath = '%~dp0%LOCAL_BIN%';" ^
  "$disk = Get-Partition -DriveLetter $driveLetter | Get-Disk;" ^
  "if (-not $disk) { Write-Host '[ERROR] Could not find disk for drive letter' $driveLetter; exit 1 }" ^
  "$diskNumber = $disk.Number;" ^
  "Write-Host 'Writing image to PhysicalDrive' $diskNumber '...';" ^
  "$srcStream = [System.IO.File]::OpenRead($imagePath);" ^
  "$destHandle = [System.IO.File]::OpenWrite('\\\\.\\PhysicalDrive' + $diskNumber);" ^
  "$buffer = New-Object byte[] 1048576;" ^
  "$totalBytes = $srcStream.Length;" ^
  "$written = 0;" ^
  "while (($read = $srcStream.Read($buffer, 0, $buffer.Length)) -gt 0) {" ^
  "  $destHandle.Write($buffer, 0, $read);" ^
  "  $written += $read;" ^
  "  Write-Progress -Activity 'Writing image' -Status ('{0:N0} / {1:N0} MB' -f ($written/1MB), ($totalBytes/1MB)) -PercentComplete (($written / $totalBytes) * 100);" ^
  "}" ^
  "$srcStream.Close();" ^
  "$destHandle.Close();" ^
  "Write-Host 'Done!';"

if errorlevel 1 (
    echo [ERROR] Failed to write image.
    pause
    exit /b 1
)

echo.
echo ===================================================
echo   FLASH COMPLETE
echo   You can now copy your scripts onto the USB drive.
echo ===================================================
pause
