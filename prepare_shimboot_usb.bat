@echo off
setlocal enabledelayedexpansion

:: =====================================================================
:: 1. AUTO-ELEVATE TO ADMINISTRATOR
:: =====================================================================
net session >nul 2>&1
if %errorLevel% neq 0 (
    echo Requesting administrative privileges...
    :: The /k flag ensures the new admin window stays open
    powershell -Command "Start-Process cmd -ArgumentList '/k cd /d \"%~dp0\" && \"%~f0\"' -Verb RunAs"
    exit /b
)

echo ===================================================
echo   Chromebook Shimboot Local USB Direct Writer
echo   (Bypass Edition + WebUSB Compound)
echo ===================================================
echo.

:: =====================================================================
:: 2. FILE VERIFICATION
:: =====================================================================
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

if "%USB_DRIVE%"=="" (
    echo [ERROR] No drive letter entered.
    pause
    exit /b 1
)

echo.
echo [WARNING] This will ERASE ALL DATA on drive %USB_DRIVE%:.
echo The script will now write the image directly to the physical disk.
pause

:: =====================================================================
:: 3. DIRECT FLASH PROCESS (Bypassing Windows Locks)
:: =====================================================================
echo.
echo Copying image to temporary folder to prevent file locks...
set "TEMP_BIN=%TEMP%\shimboot_temp.bin"
copy /Y "%LOCAL_BIN%" "%TEMP_BIN%" >nul

set "PS_SCRIPT=%TEMP%\flash_usb.ps1"

:: Create the stable PowerShell script file
echo param([string]$DriveLetter, [string]$ImagePath) > "%PS_SCRIPT%"
echo $ErrorActionPreference = 'Stop' >> "%PS_SCRIPT%"
echo try { >> "%PS_SCRIPT%"
echo     $disk = Get-Partition -DriveLetter $DriveLetter -ErrorAction Stop ^| Get-Disk >> "%PS_SCRIPT%"
echo     $diskNumber = $disk.Number >> "%PS_SCRIPT%"
echo     Write-Host 'Forcing disk offline to bypass Windows locks...' >> "%PS_SCRIPT%"
echo     Set-Disk -Number $diskNumber -IsOffline $true -ErrorAction SilentlyContinue >> "%PS_SCRIPT%"
echo     Write-Host 'Writing image to PhysicalDrive' $diskNumber '...' >> "%PS_SCRIPT%"
echo     $srcStream = [System.IO.File]::OpenRead($ImagePath) >> "%PS_SCRIPT%"
echo     $destHandle = [System.IO.File]::OpenWrite('\\.\PhysicalDrive' + $diskNumber) >> "%PS_SCRIPT%"
echo     $buffer = New-Object byte[] 1048576 >> "%PS_SCRIPT%"
echo     $totalBytes = $srcStream.Length >> "%PS_SCRIPT%"
echo     $written = 0 >> "%PS_SCRIPT%"
echo     while (($read = $srcStream.Read($buffer, 0, $buffer.Length)) -gt 0) { >> "%PS_SCRIPT%"
echo         $destHandle.Write($buffer, 0, $read) >> "%PS_SCRIPT%"
echo         $written += $read >> "%PS_SCRIPT%"
echo         Write-Progress -Activity 'Writing image' -Status ('{0:N0} / {1:N0} MB' -f ($written/1MB), ($totalBytes/1MB)) -PercentComplete (($written / $totalBytes) * 100) >> "%PS_SCRIPT%"
echo     } >> "%PS_SCRIPT%"
echo     Write-Host 'Success!' -ForegroundColor Green >> "%PS_SCRIPT%"
echo } catch { >> "%PS_SCRIPT%"
echo     Write-Host 'ERROR: ' $_.Exception.Message -ForegroundColor Red >> "%PS_SCRIPT%"
echo } finally { >> "%PS_SCRIPT%"
echo     if ($null -ne $srcStream) { $srcStream.Close() } >> "%PS_SCRIPT%"
echo     if ($null -ne $destHandle) { $destHandle.Close() } >> "%PS_SCRIPT%"
echo     Write-Host 'Bringing disk back online...' >> "%PS_SCRIPT%"
echo     Set-Disk -Number $diskNumber -IsOffline $false -ErrorAction SilentlyContinue >> "%PS_SCRIPT%"
echo } >> "%PS_SCRIPT%"

:: Execute the PowerShell script
powershell -NoProfile -ExecutionPolicy Bypass -File "%PS_SCRIPT%" -DriveLetter "%USB_DRIVE%" -ImagePath "%TEMP_BIN%"

:: Cleanup temp files
if exist "%TEMP_BIN%" del /F /Q "%TEMP_BIN%"
if exist "%PS_SCRIPT%" del /F /Q "%PS_SCRIPT%"

if errorlevel 1 (
    echo.
    echo [ERROR] Flash process failed. See error above.
    pause
    exit /b 1
)

:: =====================================================================
:: 4. COMPOUND WEBUSB TESTING API IMPLICATION
:: =====================================================================
echo.
echo ===================================================
echo   FLASH COMPLETE
echo   Compounding WebUSB Testing API implications...
echo ===================================================
echo.

:: Wait a moment for Windows to remount the newly flashed partition
timeout /t 3 >nul

set "HARNESS=%USB_DRIVE%:\webusb_test.html"

(
echo ^<!DOCTYPE html^>
echo ^<html^>
echo ^<head^>^<title^>WebUSB Test API^</title^>^</head^>
echo ^<body^>
echo ^<h1^>WebUSB Testing API Active^</h1^>
echo ^<script^>
echo // Run this in a Chromium test binary with WebUSBTesting enabled.
echo async function runTest^(^) {
echo     try {
echo         await navigator.usb.test.initialize^(^);
echo         let fakeDeviceInit = { usbVersionMajor: 2, usbVersionMinor: 0, usbVersionSubminor: 0, deviceClass: 0xFF, deviceSubclass: 0xFF, deviceProtocol: 0xFF, vendorId: 0x1234, productId: 0xABCD, deviceVersionMajor: 1, deviceVersionMinor: 0, deviceVersionSubminor: 0, configurations: [] };
echo         let fakeDevice = navigator.usb.test.addFakeDevice^(fakeDeviceInit^);
echo         console.log^("Fake Device Added: ", fakeDevice^);
echo         let devices = await navigator.usb.getDevices^(^);
echo         console.log^("Devices found: ", devices.length^);
echo         alert^("WebUSB Test API Initialized. Check console for output."^);
echo     } catch ^(e^) {
echo         console.error^("WebUSB Test API not available or blocked: ", e^);
echo         alert^("Error: " + e.message^);
echo     }
echo }
echo window.onload = runTest;
echo ^</script^>
echo ^</body^>
echo ^</html^>
) > "%HARNESS%"

echo WebUSB Test Harness injected at: %HARNESS%
echo.
echo You can now copy your MrChromebox scripts to the USB drive.
echo.
pause
