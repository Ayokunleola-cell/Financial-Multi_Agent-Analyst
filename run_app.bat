@echo off
echo Starting Stoicism Financial Platform (Frontend + Backend)...

:: Start Backend
start "Backend (FastAPI)" cmd /k "cd backend && call venv\Scripts\activate && uvicorn app.main:app --reload --port 8000"

:: Start Frontend
start "Frontend (Next.js)" cmd /k "cd frontend && npm run dev"

echo Services started!
echo Frontend: http://localhost:3000
echo Backend: http://localhost:8000/docs
pause
