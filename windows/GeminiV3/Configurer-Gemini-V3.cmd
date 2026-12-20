@echo off
setlocal
set "FIXROOT=%~dp0"
powershell.exe -NoProfile -Command "if(-not ([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)){try{Start-Process -FilePath ($env:FIXROOT+'Configurer-Gemini-V3.cmd') -Verb RunAs -ErrorAction Stop;exit 5}catch{exit 1}}"
if "%errorlevel%"=="5" exit /b
if errorlevel 1 goto end
powershell.exe -NoProfile -Command "$ErrorActionPreference='Stop';$p=(Get-ItemProperty 'HKLM:\SYSTEM\CurrentControlSet\Services\odoo-server-19.0\Parameters').Application.Trim([char]34); & $p -I -B (Join-Path $env:FIXROOT 'setup.py')"
:end
pause
