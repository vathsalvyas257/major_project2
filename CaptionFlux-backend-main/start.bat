@echo off
echo Starting CaptionFlux Backend...
.\venv\Scripts\uvicorn.exe app.main:app --host 0.0.0.0 --port 8000 --reload
pause
