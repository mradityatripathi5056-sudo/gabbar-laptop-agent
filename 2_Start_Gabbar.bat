@echo off
title Gabbar Laptop Agent
set "DEST=%LOCALAPPDATA%\GabbarAgent"
if exist "%DEST%\python\pythonw.exe" (
  start "" "%DEST%\python\pythonw.exe" "%DEST%\GabbarAgent.py" --open
) else (
  echo Gabbar app abhi install nahi hai. Pehle 1_Install_Gabbar.bat chalao.
  pause
)
