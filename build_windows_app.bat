@echo off
setlocal
cd /d "%~dp0"

if exist "backend\.venv\Scripts\activate.bat" (
  call "backend\.venv\Scripts\activate.bat"
)

rmdir /s /q "build" 2>nul
rmdir /s /q "dist" 2>nul

pyinstaller --clean --noconfirm exam_seating_desktop.spec

if errorlevel 1 (
  echo.
  echo Windows application build failed.
  pause
  exit /b 1
)

echo.
echo Build complete.
echo Output: dist\ExamSeatingDesktopApp\ExamSeatingDesktopApp.exe
pause

endlocal
