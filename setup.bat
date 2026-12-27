@echo off
rem Windows: klik dua kali file ini. Belum pernah dites di komputer Windows.
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0setup.ps1" %*
set KODE=%ERRORLEVEL%
if "%KSA_DIAM%"=="" pause
exit /b %KODE%
