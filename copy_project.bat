@echo off
setlocal

set "SRC=%~dp0qsequoia2"
set "DEST=%APPDATA%\QGIS\QGIS3\profiles\default\python\plugins"

xcopy "%SRC%" "%DEST%\qsequoia2\" /E /H /Y /I
if errorlevel 1 exit /b 1

echo qsequoia2 copied to "%DEST%"