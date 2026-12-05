@echo off
setlocal enabledelayedexpansion

:: Resolve the USB drive root dynamically regardless of assigned drive letter
set "USB_ROOT=%~dp0"
echo [USB] Detected root: %USB_ROOT%

:: 1. Normalize all .sh scripts on the USB drive from CRLF to LF for ChromeOS
echo [1/3] Normalizing .sh line endings (CRLF -^> LF)...
powershell -NoProfile -Command ^
  "Get-ChildItem -Path '%USB_ROOT%' -Filter '*.sh' | ForEach-Object { " ^
  "  $raw = [System.IO.File]::ReadAllText($_.FullName); " ^
  "  if ($raw.Contains(\"`r`n\")) { " ^
  "    [System.IO.File]::WriteAllText($_.FullName, $raw.Replace(\"`r`n\", \"`n\")); " ^
  "    Write-Host ('  [FIXED LF] ' + $_.Name) " ^
  "  } else { " ^
  "    Write-Host ('  [OK LF]    ' + $_.Name) " ^
  "  } " ^
  "}"

:: 2. Verify required firmware and model files on USB
echo [2/3] Checking USB payload...
if exist "%USB_ROOT%firmware-util.sh" (
    echo   [OK] firmware-util.sh found
) else (
    echo   [WARN] firmware-util.sh missing from %USB_ROOT%
)

set "GGUF_FILE="
for %%F in ("%USB_ROOT%*.gguf") do (
    set "GGUF_FILE=%%F"
    echo   [OK] Model found: %%~nxF
)

:: 3. Launch local llama-server on 127.0.0.1:8080 if llama-server is installed
if defined GGUF_FILE (
    where llama-server >nul 2>&1
    if !errorlevel! equ 0 (
        echo [3/3] Starting llama-server on http://127.0.0.1:8080 ...
        start "llama-server" llama-server -m "!GGUF_FILE!" --host 127.0.0.1 --port 8080
    ) else (
        echo [3/3] llama-server not found in PATH; USB drive is verified for Chromebook.
    )
) else (
    echo [3/3] No .gguf file found on %USB_ROOT%.
)

echo [DONE] USB check complete.
pause
