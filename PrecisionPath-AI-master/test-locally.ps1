# Test PrecisionPath AI locally with Minikube
# This script sets up a local Kubernetes environment for testing

param(
    [switch]$Setup,
    [switch]$Deploy,
    [switch]$Dashboard,
    [switch]$Teardown
)

function Write-Step {
    param([string]$message)
    Write-Host "$(Get-Date -Format 'yyyy-MM-dd HH:mm:ss') - $message" -ForegroundColor Cyan
}

if ($Setup) {
    Write-Step "Setting up Minikube..."
    
    # Check if Minikube is installed
    $minikubeInstalled = Get-Command minikube -ErrorAction SilentlyContinue
    if (-not $minikubeInstalled) {
        Write-Host "Minikube not found. Please install it first:" -ForegroundColor Yellow
        Write-Host "Run: choco install minikube" -ForegroundColor Yellow
        exit 1
    }
    
    # Start Minikube with enough resources for the application
    Write-Step "Starting Minikube with 4 CPUs and 8GB RAM..."
    minikube start --cpus=4 --memory=8192 --disk-size=50g
    
    # Enable necessary addons
    Write-Step "Enabling necessary Minikube addons..."
    minikube addons enable ingress
    minikube addons enable metrics-server
    minikube addons enable dashboard
    
    # Set Docker environment to use Minikube's Docker daemon
    Write-Step "Configuring Docker environment..."
    Write-Host "To configure your shell to use Minikube's Docker daemon, run:" -ForegroundColor Green
    Write-Host "& minikube -p minikube docker-env | Invoke-Expression" -ForegroundColor Yellow
    
    Write-Host "Minikube setup complete. You can now build your images and deploy your application." -ForegroundColor Green
}

if ($Deploy) {
    Write-Step "Building Docker images in Minikube..."
    
    # Set Docker environment to use Minikube's Docker daemon
    & minikube -p minikube docker-env | Invoke-Expression
    
    # Build images directly in Minikube's Docker
    Write-Step "Building frontend image..."
    docker build -t frontend:latest ./frontend
    
    Write-Step "Building backend image..."
    docker build -t backend:latest ./backend
    
    Write-Step "Building ML model image..."
    docker build -t ml-model:latest -f ./ml-model/Dockerfile.direct ./ml-model
    
    # Create development namespace
    Write-Step "Creating development namespace..."
    kubectl create namespace precisionpath-dev --dry-run=client -o yaml | kubectl apply -f -
    
    # Update image references in deployment files for local testing
    Write-Step "Updating Kubernetes manifests for local testing..."
    $tempDir = "kubernetes-local"
    if (-not (Test-Path $tempDir)) {
        New-Item -ItemType Directory -Path $tempDir | Out-Null
    }
    
    # Copy and modify Kubernetes files
    Get-ChildItem ./kubernetes -Filter *.yaml | ForEach-Object {
        $content = Get-Content $_.FullName -Raw
        # Replace image references to use local images
        $updatedContent = $content -replace "image: .*/([^:]+)(:[^:]+)?", "image: `$1:latest"
        # Set imagePullPolicy to Never to use local images
        $updatedContent = $updatedContent -replace "imagePullPolicy: Always", "imagePullPolicy: Never"
        if (-not ($updatedContent -match "imagePullPolicy:")) {
            $updatedContent = $updatedContent -replace "(\s+image: .+)", "`$1`n        imagePullPolicy: Never"
        }
        Set-Content "$tempDir/$($_.Name)" -Value $updatedContent
    }
    
    # Apply local configuration
    Write-Step "Deploying application to Minikube..."
    kubectl apply -f $tempDir/config.yaml -n precisionpath-dev
    
    # Apply storage classes and persistent volumes
    kubectl apply -f $tempDir/mongodb-statefulset.yaml -n precisionpath-dev
    kubectl apply -f $tempDir/ml-statefulset.yaml -n precisionpath-dev
    
    # Apply deployments
    kubectl apply -f $tempDir/backend-deployment.yaml -n precisionpath-dev
    kubectl apply -f $tempDir/frontend-deployment.yaml -n precisionpath-dev
    
    # Apply services and ingress
    kubectl apply -f $tempDir/ingress.yaml -n precisionpath-dev
    
    # Wait for deployments to be ready
    Write-Step "Waiting for deployments to be ready..."
    kubectl rollout status deployment/frontend -n precisionpath-dev
    kubectl rollout status deployment/backend -n precisionpath-dev
    
    # Get the application URL
    Write-Step "Exposing services..."
    Write-Host "To access the frontend service, run: minikube service frontend -n precisionpath-dev" -ForegroundColor Green
    Write-Host "To access the backend service, run: minikube service backend -n precisionpath-dev" -ForegroundColor Green
    Write-Host "To access the ML model service, run: minikube service ml-model -n precisionpath-dev" -ForegroundColor Green
}

if ($Dashboard) {
    Write-Step "Opening Minikube dashboard..."
    minikube dashboard
}

if ($Teardown) {
    Write-Step "Tearing down Minikube..."
    minikube delete
    Write-Host "Minikube has been deleted." -ForegroundColor Green
}

if (-not ($Setup -or $Deploy -or $Dashboard -or $Teardown)) {
    Write-Host "No action specified. Use -Setup, -Deploy, -Dashboard, or -Teardown switches." -ForegroundColor Yellow
    Write-Host "Example: ./test-locally.ps1 -Setup -Deploy" -ForegroundColor Yellow
}
