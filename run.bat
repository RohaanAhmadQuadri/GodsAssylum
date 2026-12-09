@echo off
title Gods Assylum
cd /d "%~dp0"

echo ===============================================================================
echo                GOD'S ASSYLUM -- THE INNER CIRCLE
echo                   "Not Everyone Belongs Here."
echo ===============================================================================
echo.
echo  [*] Starting God's Assylum platform...
echo.

if not exist "backend\.env" (
    copy backend\.env.example backend\.env >nul
)

if not exist "backend\app\uploads\avatars" (
    mkdir "backend\app\uploads\avatars" >nul 2>&1
)

if not exist "backend\app\uploads\chat" (
    mkdir "backend\app\uploads\chat" >nul 2>&1
)

:: 1. Database & Schema check
cd /d "%~dp0backend"
if exist "venv\Scripts\python.exe" (
    venv\Scripts\python.exe -c "from app.database.database import Base, engine; import app.models; Base.metadata.create_all(bind=engine)"
)

:: 2. Start FastAPI Backend silently in the background
echo  [+] Launching Backend API (Port 8000)...
start /b "" "%~dp0backend\venv\Scripts\python.exe" -m uvicorn main:app --host 127.0.0.1 --port 8000

:: 3. Launch Frontend and open browser
echo  [+] Launching React Web Application (Port 3000)...
echo.
echo ===============================================================================
echo   Credentials:
echo     Username: admin
echo     Password: Admin@GodsAssylum2026!
echo.
echo   URL: http://localhost:3000
echo ===============================================================================
echo.

cd /d "%~dp0frontend"
call npm start

pause
