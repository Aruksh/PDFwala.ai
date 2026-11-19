@echo off
echo Stopping PDFwala frontend and backend windows...
for /f "tokens=2" %%p in ('tasklist /fi "WINDOWTITLE eq PDFwala*" /fo csv /nh') do (
  taskkill /PID %%~p /F >nul 2>&1
)
