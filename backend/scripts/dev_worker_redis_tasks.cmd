@echo off
set APP_ENV=development
set CAREERPILOT_STORE=json
set AI_OUTPUT_MODE=fallback
set AI_TASK_USE_REDIS=true
cd /d D:\NewAgent\backend
D:\NewAgent\backend\.venv-win\Scripts\python.exe -m app.task_worker >> D:\NewAgent\backend\worker.cmd.log 2>&1
