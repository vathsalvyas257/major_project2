# run_backend.ps1
Write-Host "Starting CaptionFlux Backend..." -ForegroundColor Cyan

# Ensure the virtual environment exists
if (-not (Test-Path ".\venv")) {
    Write-Host "Virtual environment not found. Please run the setup first." -ForegroundColor Red
    exit
}

# Start uvicorn using the venv's python/uvicorn
.\venv\Scripts\uvicorn.exe app.main:app --host 0.0.0.0 --port 8000 --reload
