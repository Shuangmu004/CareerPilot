@echo off
set APP_ENV=development
set CAREERPILOT_STORE=json
set AI_OUTPUT_MODE=fallback
set AI_TASK_USE_REDIS=true
cd /d D:\NewAgent\backend
D:\NewAgent\backend\.venv-win\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000 >> D:\NewAgent\backend\server.cmd.log 2>&1
