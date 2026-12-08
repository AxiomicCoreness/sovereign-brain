@echo off
setlocal enabledelayedexpansion

:: =====================================================================
:: 1. AUTO-ELEVATION & WINDOW PERSISTENCE
:: =====================================================================
:: Check if running as Admin
net session >nul 2>&1
if %errorLevel% neq 0 (
    echo Requesting administrative privileges...
    :: Uses '/k' to force the new Admin window to STAY OPEN
    powershell -Command "Start-Process cmd -ArgumentList '/k cd /d \"%~dp0\" && \"%~f0\"' -Verb RunAs"
    exit /b
)

:: =====================================================================
:: 2. FILE VERIFICATION
:: =====================================================================
echo ===================================================
echo   Chromebook Shimboot Direct USB Writer
echo ===================================================
echo.

set "LOCAL_BIN=shimboot_snappy.bin"

if not exist "%LOCAL_BIN%" (
    echo [ERROR] Could not find %LOCAL_BIN% in the current directory.
    echo Please make sure the .bin file is in the exact same folder as this script.
    pause
    exit /b 1
)

:: Verify file size to ensure it's not a corrupted 0-byte download
for %%A in ("%LOCAL_BIN%") do set "FILE_SIZE=%%~zA"
if %FILE_SIZE% LSS 1000000 (
    echo [ERROR] %LOCAL_BIN% appears to be corrupted or too small ^(%FILE_SIZE% bytes^).
    pause
    exit /b 1
)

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

:: =====================================================================
:: 3. PREPARE AND FLASH IMAGE
:: =====================================================================
echo.
echo [1/3] Copying image to temporary system storage to bypass file locks...
set "TEMP_BIN=%TEMP%\shimboot_temp.bin"
copy /Y "%LOCAL_BIN%" "%TEMP_BIN%" >nul
if errorlevel 1 (
    echo [ERROR] Failed to copy image to temp folder. Check disk space.
    pause
    exit /b 1
)

echo [2/3] Generating temporary PowerShell script...
set "PS_SCRIPT=%TEMP%\flash_usb.ps1"

:: Create the robust PowerShell script file
echo param([string]$DriveLetter, [string]$ImagePath) > "%PS_SCRIPT%"
echo $ErrorActionPreference = 'Stop' >> "%PS_SCRIPT%"
echo try { >> "%PS_SCRIPT%"
echo     Write-Host 'Finding physical disk for drive' $DriveLetter... >> "%PS_SCRIPT%"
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

echo [3/3] Flashing drive %USB_DRIVE%:...
echo.
powershell -NoProfile -ExecutionPolicy Bypass -File "%PS_SCRIPT%" -DriveLetter "%USB_DRIVE%" -ImagePath "%TEMP_BIN%"

:: Cleanup Flash Temp Files
if exist "%TEMP_BIN%" del /F /Q "%TEMP_BIN%"
if exist "%PS_SCRIPT%" del /F /Q "%PS_SCRIPT%"

echo.
echo ===================================================
echo   FLASH PROCESS FINISHED
echo   Please manually copy your MrChromebox scripts 
echo   (firmware-util.sh, etc.) to the USB drive now.
echo ===================================================
echo.

:: =====================================================================
:: 4. APPENDED PYTHON CODE EXECUTION (LLAMA-CPP-PYTHON)
:: =====================================================================
echo ===================================================
echo   PYTHON SETUP: Installing llama-cpp-python
echo ===================================================

python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo [WARNING] Python is not installed or not in your PATH.
    echo Skipping the installation of llama-cpp-python.
    echo Please install Python from python.org and check "Add to PATH".
) else (
    echo Python found. Executing installation script...
    
    :: Execute the exact python code you requested
    python -c "import sys, subprocess; subprocess.run([sys.executable, '-m', 'pip', 'install', '-q', 'llama-cpp-python'])"
    
    if %errorlevel% equ 0 (
        echo.
        echo [SUCCESS] llama-cpp-python has been installed successfully.
    ) else (
        echo.
        echo [ERROR] Failed to install llama-cpp-python. Check your pip configuration.
    )
)

echo.
echo All tasks finished.
pause
