@echo off
title Gabbar Laptop Agent - Band karo
powershell -NoProfile -Command "Get-CimInstance Win32_Process | Where-Object { $_.Name -like 'python*' -and $_.CommandLine -like '*GabbarAgent.py*' } | ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }"
echo Gabbar band ho gaya. Dobara chalana ho to Desktop wala Gabbar shortcut dabao.
pause
