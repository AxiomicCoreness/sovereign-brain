@echo off
setlocal enabledelayedexpansion

:: =====================================================================
:: 1. AUTO-ELEVATE TO ADMIN (Bypasses UAC lock)
:: =====================================================================
net session >nul 2>&1
if %errorLevel% neq 0 (
    echo Requesting administrative privileges...
    powershell -Command "Start-Process cmd -ArgumentList '/k cd /d \"%~dp0\" && \"%~f0\"' -Verb RunAs"
    exit /b
)

echo ===================================================
echo   Shimboot Direct Flasher + WebUSB Test Harness
echo ===================================================
echo.

:: =====================================================================
:: 2. FILE VERIFICATION
:: =====================================================================
set "LOCAL_BIN=shimboot_snappy.bin"

if not exist "%LOCAL_BIN%" (
    echo [ERROR] Could not find %LOCAL_BIN% in this folder.
    pause
    exit /b 1
)

echo Found local file: %LOCAL_BIN%
echo.

set /p USB_DRIVE="Enter your USB drive letter (e.g., D): "
set "USB_DRIVE=%USB_DRIVE::=%"
if "%USB_DRIVE%"=="" (
    echo [ERROR] No drive letter entered.
    pause
    exit /b 1
)

:: =====================================================================
:: 3. DIRECT FLASH PROCESS (Bypasses Windows Locks)
:: =====================================================================
echo.
echo Flashing drive %USB_DRIVE%:... Please wait.
echo.

set "PS_SCRIPT=%TEMP%\flash_usb.ps1"

:: Create the PowerShell script to force offline and write raw bytes
echo $ErrorActionPreference = 'Stop' > "%PS_SCRIPT%"
echo $driveLetter = '%USB_DRIVE%' >> "%PS_SCRIPT%"
echo $imagePath = '%~dp0%LOCAL_BIN%' >> "%PS_SCRIPT%"
echo try { >> "%PS_SCRIPT%"
echo     $disk = Get-Partition -DriveLetter $driveLetter -ErrorAction Stop ^| Get-Disk >> "%PS_SCRIPT%"
echo     $diskNumber = $disk.Number >> "%PS_SCRIPT%"
echo     Set-Disk -Number $diskNumber -IsOffline $true -ErrorAction SilentlyContinue >> "%PS_SCRIPT%"
echo     $srcStream = [System.IO.File]::OpenRead($imagePath) >> "%PS_SCRIPT%"
echo     $destHandle = [System.IO.File]::OpenWrite('\\.\PhysicalDrive' + $diskNumber) >> "%PS_SCRIPT%"
echo     $buffer = New-Object byte[] 1048576 >> "%PS_SCRIPT%"
echo     $totalBytes = $srcStream.Length >> "%PS_SCRIPT%"
echo     $written = 0 >> "%PS_SCRIPT%"
echo     while (($read = $srcStream.Read($buffer, 0, $buffer.Length)) -gt 0) { >> "%PS_SCRIPT%"
echo         $destHandle.Write($buffer, 0, $read) >> "%PS_SCRIPT%"
echo         $written += $read >> "%PS_SCRIPT%"
echo         Write-Progress -Activity 'Writing Image' -Status ('{0:N0} / {1:N0} MB' -f ($written/1MB), ($totalBytes/1MB)) -PercentComplete (($written / $totalBytes) * 100) >> "%PS_SCRIPT%"
echo     } >> "%PS_SCRIPT%"
echo     $srcStream.Close() >> "%PS_SCRIPT%"
echo     $destHandle.Close() >> "%PS_SCRIPT%"
echo } finally { >> "%PS_SCRIPT%"
echo     Write-Host 'Bringing disk online...' >> "%PS_SCRIPT%"
echo     Set-Disk -Number $diskNumber -IsOffline $false -ErrorAction SilentlyContinue >> "%PS_SCRIPT%"
echo } >> "%PS_SCRIPT%"

:: Execute the raw write
powershell -NoProfile -ExecutionPolicy Bypass -File "%PS_SCRIPT%"
if exist "%PS_SCRIPT%" del /F /Q "%PS_SCRIPT%"

:: =====================================================================
:: 4. COMPOUND IMPLICATION: Inject WebUSB Testing API Harness
:: =====================================================================
echo.
echo [SUCCESS] Flash Complete.
echo Compounding WebUSB Testing API implications...

:: Wait for the OS to recognize the newly flashed drive partition
timeout /t 3 >nul

:: Create the HTML test harness directly on the USB drive
set "HARNESS=%USB_DRIVE%:\webusb_test.html"

(
echo ^<!DOCTYPE html^>
echo ^<html^>
echo ^<head^>^<title^>WebUSB Test API^</title^>^</head^>
echo ^<body^>
echo ^<h1^>WebUSB Testing API Active^</h1^>
echo ^<script^>
echo // This script assumes the Chromium test binary with WebUSBTesting enabled.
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

echo.
echo ===================================================
echo   COMPOUND IMPLEMENTATION FINISHED
echo ===================================================
echo  1. Shimboot flashed to %USB_DRIVE%:
echo  2. WebUSB Testing API harness injected at:
echo     %HARNESS%
echo.
echo  Boot the Chromebook, open the test binary, and 
echo  load webusb_test.html to simulate USB hardware.
echo ===================================================
pause
