# RBS.AI Local Run Script (Windows PowerShell)
# Sets up venvs, installs dependencies, and runs everything locally

Write-Host "Starting R.B.S.AI Local Setup..." -ForegroundColor Cyan

$CurrentDir = Get-Location

# 1. Check PostgreSQL Database (Identity depends on it)
Write-Host "Checking for PostgreSQL..." -ForegroundColor Yellow
Write-Host "Please ensure you have PostgreSQL running locally on port 5432."
Write-Host "Create a database called 'rbsai' with password 'postgres'."

# 2. Setup Ingestion Service (Python)
Write-Host "`n[1/4] Setting up Ingestion Service..." -ForegroundColor Green
Set-Location "$CurrentDir\services\ingestion"
if (-not (Test-Path ".venv")) {
    python -m venv .venv
}
& .venv\Scripts\Activate.ps1
pip install -r requirements.txt
# Start ingestion in background
Start-Process -NoNewWindow -FilePath "powershell.exe" -ArgumentList "-NoExit -Command `"cd '$CurrentDir\services\ingestion'; & .venv\Scripts\Activate.ps1; uvicorn app.main:app --host 0.0.0.0 --port 4002`""

# 3. Setup RAG Service (Python)
Write-Host "`n[2/4] Setting up RAG Service..." -ForegroundColor Green
Set-Location "$CurrentDir\services\rag"
if (-not (Test-Path ".venv")) {
    python -m venv .venv
}
& .venv\Scripts\Activate.ps1
pip install -r requirements.txt
# Start RAG in background
Start-Process -NoNewWindow -FilePath "powershell.exe" -ArgumentList "-NoExit -Command `"cd '$CurrentDir\services\rag'; & .venv\Scripts\Activate.ps1; uvicorn app.main:app --host 0.0.0.0 --port 4003`""

# 4. Setup Node Services
Write-Host "`n[3/4] Setting up Identity Service..." -ForegroundColor Green
Set-Location "$CurrentDir\services\identity"
npm.cmd install
Start-Process -NoNewWindow -FilePath "powershell.exe" -ArgumentList "-NoExit -Command `"cd '$CurrentDir\services\identity'; npm.cmd run dev`""

Write-Host "`n[4/4] Setting up API Gateway..." -ForegroundColor Green
Set-Location "$CurrentDir\services\api-gateway"
npm.cmd install
Start-Process -NoNewWindow -FilePath "powershell.exe" -ArgumentList "-NoExit -Command `"cd '$CurrentDir\services\api-gateway'; npm.cmd run dev`""

# 5. Setup Frontend
Write-Host "`n[5/5] Setting up Frontend..." -ForegroundColor Green
Set-Location "$CurrentDir\frontend"
npm.cmd install
Start-Process -NoNewWindow -FilePath "powershell.exe" -ArgumentList "-NoExit -Command `"cd '$CurrentDir\frontend'; npm.cmd run dev`""

Set-Location $CurrentDir
Write-Host "`nAll services starting in separate background windows!" -ForegroundColor Cyan
Write-Host "Frontend will be available at: http://localhost:3000"
Write-Host "Gateway running on: http://localhost:4000"
