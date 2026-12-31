@echo off
cd /d "%~dp0"
chcp 65001 >nul
if not exist "%~dp0.venv\Scripts\pythonw.exe" (
    echo Не найдено окружение .venv.
    pause
    exit /b 1
)
if not exist "%~dp0Resize_File_Dialogs.pyw" (
    echo Не найден Resize_File_Dialogs.pyw.
    pause
    exit /b 1
)
start "" "%~dp0.venv\Scripts\pythonw.exe" "%~dp0Resize_File_Dialogs.pyw" %*
