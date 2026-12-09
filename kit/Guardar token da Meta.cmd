@echo off
chcp 65001 >nul
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0ferramentas\guardar_token_meta.ps1"
echo.
pause
