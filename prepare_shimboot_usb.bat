@echo off
setlocal

:: =====================================================================
:: 1. AUTO-ELEVATE TO ADMINISTRATOR
:: =====================================================================
net session >nul 2>&1
if %errorLevel% neq 0 (
    echo Requesting administrative privileges...
    powershell -Command "Start-Process cmd -ArgumentList '/k cd /d \"%~dp0\" && \"%~f0\"' -Verb RunAs"
    exit /b
)

echo ===================================================
echo   Shimboot Direct Flasher (Rufus CLI Engine)
echo ===================================================
echo.

:: =====================================================================
:: 2. FILE VERIFICATION
:: =====================================================================
set "LOCAL_BIN=shimboot_snappy.bin"
set "RUFUS_EXE=rufus-4.16_x86.exe"

if not exist "%LOCAL_BIN%" (
    echo [ERROR] Could not find %LOCAL_BIN% in this folder.
    pause
    exit /b 1
)

if not exist "%RUFUS_EXE%" (
    echo [ERROR] Could not find %RUFUS_EXE%.
    echo Please rename your 'rufus-4.16_x86.txt' file to 'rufus-4.16_x86.exe'.
    pause
    exit /b 1
)

echo Found image: %LOCAL_BIN%
echo Found tool:  %RUFUS_EXE%
echo.

set /p USB_DRIVE="Enter your USB drive letter (e.g., D): "
set "USB_DRIVE=%USB_DRIVE::=%"

if "%USB_DRIVE%"=="" (
    echo [ERROR] No drive letter entered.
    pause
    exit /b 1
)

:: =====================================================================
:: 3. EXECUTE RUFUS VIA COMMAND LINE
:: =====================================================================
echo.
echo [WARNING] This will ERASE ALL DATA on drive %USB_DRIVE%:.
echo Launching Rufus to perform the raw write...
echo.

:: Rufus CLI syntax:
:: -i = Image file
:: -o = Output device (Drive letter)
:: -y = Answer "Yes" to all prompts (bypasses DD mode warning and data loss warnings)
"%RUFUS_EXE%" -i "%LOCAL_BIN%" -o "%USB_DRIVE%:" -y

if %errorlevel% neq 0 (
    echo.
    echo [ERROR] Rufus encountered an error or was closed by the user.
    pause
    exit /b 1
)

echo.
echo ===================================================
echo   FLASH PROCESS FINISHED
echo ===================================================
echo.

:: =====================================================================
:: 4. COMPOUND WEBUSB TESTING API IMPLICATION
:: =====================================================================
echo Injecting WebUSB Testing API harness...
timeout /t 3 >nul

set "HARNESS=%USB_DRIVE%:\webusb_test.html"

(
echo ^<!DOCTYPE html^>
echo ^<html^>
echo ^<head^>^<title^>WebUSB Test API^</title^>^</head^>
echo ^<body^>
echo ^<h1^>WebUSB Testing API Active^</h1^>
echo ^<script^>
echo async function runTest^(^) {
echo     try {
echo         await navigator.usb.test.initialize^(^);
echo         let fakeDeviceInit = { usbVersionMajor: 2, usbVersionMinor: 0, usbVersionSubminor: 0, deviceClass: 0xFF, deviceSubclass: 0xFF, deviceProtocol: 0xFF, vendorId: 0x1234, productId: 0xABCD, deviceVersionMajor: 1, deviceVersionMinor: 0, deviceVersionSubminor: 0, configurations: [] };
echo         let fakeDevice = navigator.usb.test.addFakeDevice^(fakeDeviceInit^);
echo         console.log^("Fake Device Added: ", fakeDevice^);
echo         alert^("WebUSB Test API Initialized. Check console."^);
echo     } catch ^(e^) {
echo         alert^("Error: " + e.message^);
echo     }
echo }
echo window.onload = runTest;
echo ^</script^>
echo ^</body^>
echo ^</html^>
) > "%HARNESS%"

echo.
echo WebUSB Test Harness injected at: %HARNESS%
echo You can now copy your MrChromebox scripts to the USB drive.
echo.
pause
