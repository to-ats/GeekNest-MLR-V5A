@echo off
setlocal
cd /d "%~dp0"
title Installazione guidata GeekNest V5A
where py >nul 2>nul
if errorlevel 1 (
  echo Python non trovato. Installa Python 3 da https://www.python.org/downloads/windows/
  echo Durante l'installazione seleziona "Add Python to PATH".
  pause
  exit /b 1
)
py -3 "%~dp0install_v5a.py"
if errorlevel 1 (
  echo.
  echo Procedura terminata con errore. La radio non e' stata programmata se il backup o i controlli non sono riusciti.
)
pause
