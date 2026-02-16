@echo off
cd /d "%~dp0"
setlocal EnableDelayedExpansion

echo.
echo ============================================================
echo   VANTAGE INSURANCE PLATFORM - One-Go Setup and Launcher
echo ============================================================
echo.
echo   On a new laptop this will:
echo   1. Check for Python 3.10+ and Node.js 18+
echo   2. Create backend virtual environment (if missing)
echo   3. Install all Python dependencies (server)
echo   4. Install all frontend dependencies (npm)
echo   5. Create server\.env from template (if missing)
echo   6. Start Backend (port 8000) and Frontend (port 3000)
echo.
echo   First run can take 5-10 minutes. Later runs are quick.
echo ============================================================
echo.

:: ---------------------------------------------------------------------------
:: 0. Prerequisites (must be installed on the machine)
:: ---------------------------------------------------------------------------
echo [0/7] Checking prerequisites...
python --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Python not found.
    echo.
    echo   Install Python 3.10 or higher, then run this script again.
    echo   Download: https://www.python.org/downloads/
    echo   Or run: winget install Python.Python.3.12
    echo.
    pause
    exit /b 1
)
for /f "tokens=2" %%i in ('python --version 2^>^&1') do set PYTHON_VERSION=%%i
echo        [OK] Python %PYTHON_VERSION%

node --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Node.js not found.
    echo.
    echo   Install Node.js 18 or higher (LTS), then run this script again.
    echo   Download: https://nodejs.org/
    echo   Or run: winget install OpenJS.NodeJS.LTS
    echo.
    pause
    exit /b 1
)
for /f "tokens=1" %%i in ('node --version 2^>^&1') do set NODE_VERSION=%%i
echo        [OK] Node.js %NODE_VERSION%
echo.

:: ---------------------------------------------------------------------------
:: 1. Backend virtual environment
:: ---------------------------------------------------------------------------
echo [1/7] Backend virtual environment...
cd /d "%~dp0"
if not exist "server\venv\Scripts\python.exe" (
    echo        Creating server\venv (first time)...
    python -m venv server\venv
    if errorlevel 1 (
        echo [ERROR] Could not create server\venv. Ensure Python is installed correctly.
        pause
        exit /b 1
    )
)
echo        [OK] server\venv ready
echo.

:: ---------------------------------------------------------------------------
:: 2. Backend Python dependencies
:: ---------------------------------------------------------------------------
echo [2/7] Backend dependencies (pip install -r server\requirements.txt)...
echo        This may take 2-5 minutes on first run...
"%~dp0server\venv\Scripts\python.exe" -m pip install --upgrade pip setuptools wheel --quiet
"%~dp0server\venv\Scripts\python.exe" -m pip install -r "%~dp0server\requirements.txt"
if errorlevel 1 (
    echo [ERROR] Backend dependency install failed. Check server\requirements.txt
    pause
    exit /b 1
)
echo        [OK] Backend dependencies installed
echo.

:: ---------------------------------------------------------------------------
:: 3. Fraud detection service (optional - skip if folder missing)
:: ---------------------------------------------------------------------------
echo [3/7] Fraud detection service (optional)...
if exist "%~dp0fraud_system" (
    if not exist "%~dp0fraud_system\venv\Scripts\python.exe" (
        python -m venv "%~dp0fraud_system\venv"
    )
    "%~dp0fraud_system\venv\Scripts\python.exe" -m pip install --upgrade pip --quiet 2>nul
    "%~dp0fraud_system\venv\Scripts\python.exe" -m pip install -r "%~dp0fraud_system\requirements.txt" 2>nul
    if not errorlevel 1 echo        [OK] Fraud service deps installed
) else (
    echo        [SKIP] fraud_system folder not found
)
echo.

:: ---------------------------------------------------------------------------
:: 4. Frontend dependencies
:: ---------------------------------------------------------------------------
echo [4/7] Frontend dependencies (npm install)...
cd /d "%~dp0"
if not exist "node_modules" (
    echo        First-time npm install - may take 3-5 minutes...
)
call npm install
if errorlevel 1 (
    echo [ERROR] npm install failed. Check Node.js and network.
    pause
    exit /b 1
)
echo        [OK] Frontend dependencies ready
echo.

:: ---------------------------------------------------------------------------
:: 5. Environment file
:: ---------------------------------------------------------------------------
echo [5/7] Environment configuration...
if not exist "%~dp0server\.env" (
    echo        Creating server\.env from template...
    (
        echo GEMINI_API_KEY=your_gemini_api_key_here
        echo OPENROUTER_API_KEY=your_openrouter_api_key_here
        echo LANGSMITH_API_KEY=your_langsmith_api_key_here
        echo LANGSMITH_PROJECT=vantage-app
        echo LANGSMITH_ENDPOINT=https://api.smith.langchain.com
    ) > "%~dp0server\.env"
    echo        [CREATED] server\.env - add API keys for AI features
) else (
    echo        [OK] server\.env exists
)
echo.

:: ---------------------------------------------------------------------------
:: 6. Start backend
:: ---------------------------------------------------------------------------
echo [6/7] Starting backend (http://localhost:8000)...
start "Vantage - Backend" cmd /k "cd /d "%~dp0server" && venv\Scripts\python.exe main.py"
timeout /t 3 /nobreak >nul
echo        [OK] Backend window opened
echo.

:: ---------------------------------------------------------------------------
:: 7. Start frontend
:: ---------------------------------------------------------------------------
echo [7/7] Starting frontend (http://localhost:3000)...
start "Vantage - Frontend" cmd /k "cd /d "%~dp0" && npm run dev"
timeout /t 2 /nobreak >nul
echo        [OK] Frontend window opened
echo.

:: ---------------------------------------------------------------------------
:: Done
:: ---------------------------------------------------------------------------
echo.
echo ============================================================
echo   VANTAGE - READY
echo ============================================================
echo.
echo   Wait 10-15 seconds for servers to start, then open:
echo.
echo     Frontend:   http://localhost:3000
echo     Backend:    http://localhost:8000
echo     API Docs:   http://localhost:8000/docs
echo.
echo   Database:  server\vantage.db (SQLite)
echo   Logs:      See the two terminal windows
echo.
echo   Demo logins:
echo     Admin:  admin@vantage.com / admin123
echo     User:   tester@gmail.com / password123
echo.
echo   To stop: close both terminal windows.
echo ============================================================
echo.
echo Press any key to close this window (services keep running)...
pause >nul
