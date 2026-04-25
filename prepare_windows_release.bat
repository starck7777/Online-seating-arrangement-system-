@echo off
setlocal
cd /d "%~dp0"

set "RELEASE_DIR=%~dp0release\Exam Seating Desktop App"
set "DESKTOP_DIR=%USERPROFILE%\Desktop\Exam Seating Desktop App"
set "SHORTCUT_NAME=Exam Seating Desktop App.lnk"

call "%~dp0build_windows_app.bat"
if errorlevel 1 (
  echo.
  echo Release preparation stopped because the Windows application build failed.
  exit /b 1
)

if not exist "dist\ExamSeatingDesktopApp\ExamSeatingDesktopApp.exe" (
  echo.
  echo Could not find dist\ExamSeatingDesktopApp\ExamSeatingDesktopApp.exe after the build.
  pause
  exit /b 1
)

if exist "%RELEASE_DIR%" rmdir /s /q "%RELEASE_DIR%"
mkdir "%RELEASE_DIR%"

xcopy /e /i /y "dist\ExamSeatingDesktopApp" "%RELEASE_DIR%" >nul
copy /y "exam_seating.ico" "%RELEASE_DIR%\exam_seating.ico" >nul

(
  echo Exam Seating Desktop App
  echo.
  echo This is the packaged Windows application folder.
  echo.
  echo Run:
  echo ExamSeatingDesktopApp.exe
) > "%RELEASE_DIR%\README.txt"

if exist "%DESKTOP_DIR%" rmdir /s /q "%DESKTOP_DIR%"
mkdir "%DESKTOP_DIR%"
xcopy /e /i /y "%RELEASE_DIR%" "%DESKTOP_DIR%" >nul

powershell -NoProfile -ExecutionPolicy Bypass -Command ^
  "$ws = New-Object -ComObject WScript.Shell; " ^
  "$desktop = [Environment]::GetFolderPath('Desktop'); " ^
  "$shortcut = $ws.CreateShortcut((Join-Path $desktop '%SHORTCUT_NAME%')); " ^
  "$shortcut.TargetPath = '%DESKTOP_DIR%\ExamSeatingDesktopApp.exe'; " ^
  "$shortcut.WorkingDirectory = '%DESKTOP_DIR%'; " ^
  "$shortcut.IconLocation = '%DESKTOP_DIR%\exam_seating.ico'; " ^
  "$shortcut.Save()"

echo.
echo Release folder created:
echo %RELEASE_DIR%
echo.
echo Desktop application folder created:
echo %DESKTOP_DIR%
echo.
echo Desktop shortcut created:
echo %USERPROFILE%\Desktop\%SHORTCUT_NAME%
pause

endlocal
