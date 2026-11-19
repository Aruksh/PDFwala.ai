@echo off
setlocal
cd /d "%~dp0"
where python >nul 2>&1 || (echo Python 3.11+ is required. & exit /b 1)
where node >nul 2>&1 || (echo Node.js is required. & exit /b 1)
where npm >nul 2>&1 || (echo npm is required. & exit /b 1)
python --version
node --version
npm --version
if not exist ".venv\Scripts\python.exe" python -m venv .venv
call ".venv\Scripts\activate.bat"
python -m pip install --upgrade pip
python -m pip install -r backend\requirements.txt
cd frontend
call npm install
cd ..
if not exist ".env" copy backend\.env.example .env >nul
python -m playwright install chromium
echo Setup complete. Run start.bat.
