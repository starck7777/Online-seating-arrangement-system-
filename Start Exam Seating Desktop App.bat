@echo off
setlocal
cd /d "%~dp0"

if exist "backend\.venv\Scripts\pythonw.exe" (
  start "" "backend\.venv\Scripts\pythonw.exe" "desktop_app_entry.pyw"
) else (
  start "" pyw -3 "desktop_app_entry.pyw"
)

endlocal
