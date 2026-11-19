@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  echo Setup has not been run. Run setup.bat first.
  exit /b 1
)
start "PDFwala Backend" cmd /k "cd /d ""%~dp0backend"" && ..\.venv\Scripts\python.exe run.py"
start "PDFwala Frontend" cmd /k "cd /d ""%~dp0frontend"" && npm run dev"
echo Frontend: http://localhost:5173
echo Backend:  http://localhost:8000
echo API docs: http://localhost:8000/docs
