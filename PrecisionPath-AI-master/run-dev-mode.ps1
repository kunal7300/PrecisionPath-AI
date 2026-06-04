# Run PrecisionPath AI in development mode without ML for testing
# This script uses the lightweight development Docker Compose configuration

param(
    [switch]$Start,
    [switch]$Stop,
    [switch]$Logs,
    [switch]$Rebuild
)

function Write-Step {
    param([string]$message)
    Write-Host "$(Get-Date -Format 'yyyy-MM-dd HH:mm:ss') - $message" -ForegroundColor Cyan
}

if ($Start) {
    Write-Step "Starting PrecisionPath AI in lightweight development mode..."
    
    if ($Rebuild) {
        Write-Step "Rebuilding all containers..."
        docker-compose -f docker-compose.dev-no-ml.yml up -d --build
    } else {
        docker-compose -f docker-compose.dev-no-ml.yml up -d
    }
    
    Write-Step "Services started"
    Write-Host "Frontend available at: http://localhost:3000" -ForegroundColor Green
    Write-Host "Backend API available at: http://localhost:8000/api" -ForegroundColor Green
    Write-Host "MongoDB available at: localhost:27017" -ForegroundColor Green
}

if ($Logs) {
    Write-Step "Showing logs for all services..."
    docker-compose -f docker-compose.dev-no-ml.yml logs -f
}

if ($Stop) {
    Write-Step "Stopping all services..."
    docker-compose -f docker-compose.dev-no-ml.yml down
    Write-Host "All services stopped." -ForegroundColor Green
}

if (-not ($Start -or $Stop -or $Logs -or $Rebuild)) {
    Write-Host "No action specified. Use -Start, -Stop, -Logs, or -Rebuild switches." -ForegroundColor Yellow
    Write-Host "Example: ./run-dev-mode.ps1 -Start -Rebuild" -ForegroundColor Yellow
}
