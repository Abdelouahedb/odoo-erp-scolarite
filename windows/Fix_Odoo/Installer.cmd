@echo off
setlocal
set "FIXROOT=%~dp0"
powershell.exe -NoProfile -Command "if(-not ([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)){try{Start-Process -FilePath ($env:FIXROOT+'Installer.cmd') -Verb RunAs -ErrorAction Stop;exit 5}catch{exit 1}}"
if "%errorlevel%"=="5" exit /b
if errorlevel 1 goto fail
pushd "%~dp0"
powershell.exe -NoProfile -Command "& ([scriptblock]::Create([IO.File]::ReadAllText((Join-Path $env:FIXROOT 'lancer.ps1'))))"
if errorlevel 1 goto fail
echo.
echo Verification terminee. Testez maintenant Scolarite dans Projet_erp.
pause
exit /b 0
:fail
echo Echec. Verifiez que le ZIP est extrait et acceptez la demande administrateur.
echo En cas de probleme, envoyez une capture des dernieres lignes.
pause
exit /b 1
