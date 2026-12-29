@echo off
title Gabbar Laptop Agent - Install
color 0A
echo.
echo  GABBAR LAPTOP AGENT app install ho raha hai...
echo  System Python ki zaroorat nahi hai, app apna Python saath layega.
echo.
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0install.ps1" -LocalSource "%~dp0."
echo.
pause
