# Deploy PrecisionPath AI to Azure Kubernetes Service (AKS)
# This script automates the deployment process to AKS

param(
    [Parameter(Mandatory=$true)]
    [string]$ResourceGroup = "PrecisionPathAI",
    
    [Parameter(Mandatory=$true)]
    [string]$ClusterName = "precisionpath-cluster",
    
    [Parameter(Mandatory=$true)]
    [string]$RegistryName = "precisionpathregistry",
    
    [switch]$SetupInfrastructure,
    [switch]$BuildAndPush,
    [switch]$DeployToAKS
)

# Helper function for logging
function Write-Step {
    param([string]$message)
    Write-Host "$(Get-Date -Format 'yyyy-MM-dd HH:mm:ss') - $message" -ForegroundColor Cyan
}

if ($SetupInfrastructure) {
    Write-Step "Setting up Azure infrastructure..."
    
    # Create resource group if it doesn't exist
    az group create --name $ResourceGroup --location eastus
    
    # Create AKS cluster
    Write-Step "Creating AKS cluster (this may take several minutes)..."
    az aks create `
        --resource-group $ResourceGroup `
        --name $ClusterName `
        --node-count 3 `
        --enable-addons monitoring `
        --generate-ssh-keys `
        --enable-managed-identity
    
    # Create Azure Container Registry
    Write-Step "Creating Azure Container Registry..."
    az acr create `
        --resource-group $ResourceGroup `
        --name $RegistryName `
        --sku Standard
    
    # Attach ACR to AKS
    Write-Step "Attaching ACR to AKS..."
    az aks update `
        --resource-group $ResourceGroup `
        --name $ClusterName `
        --attach-acr $RegistryName
    
    # Create Azure Cosmos DB
    Write-Step "Creating Azure Cosmos DB with MongoDB API..."
    $cosmosAccountName = "precisionpath-db"
    az cosmosdb create `
        --name $cosmosAccountName `
        --resource-group $ResourceGroup `
        --kind MongoDB
    
    # Create Azure Storage Account
    Write-Step "Creating Azure Storage Account..."
    $storageAccountName = "precisionpathstorage"
    az storage account create `
        --name $storageAccountName `
        --resource-group $ResourceGroup `
        --location eastus `
        --sku Standard_LRS
    
    # Create storage container
    Write-Step "Creating storage container for medical images..."
    $storageKey = $(az storage account keys list --account-name $storageAccountName --resource-group $ResourceGroup --query "[0].value" -o tsv)
    az storage container create `
        --name "medical-images" `
        --account-name $storageAccountName `
        --account-key $storageKey
}

if ($BuildAndPush) {
    Write-Step "Building and pushing Docker images to ACR..."
    
    # Login to ACR
    az acr login --name $RegistryName
    
    # Build and push frontend
    Write-Step "Building and pushing frontend image..."
    docker build -t "$RegistryName.azurecr.io/frontend:latest" ./frontend
    docker push "$RegistryName.azurecr.io/frontend:latest"
    
    # Build and push backend
    Write-Step "Building and pushing backend image..."
    docker build -t "$RegistryName.azurecr.io/backend:latest" ./backend
    docker push "$RegistryName.azurecr.io/backend:latest"
    
    # Build and push ML model
    Write-Step "Building and pushing ML model image..."
    docker build -t "$RegistryName.azurecr.io/ml-model:latest" -f ./ml-model/Dockerfile.prod ./ml-model
    docker push "$RegistryName.azurecr.io/ml-model:latest"
}

if ($DeployToAKS) {
    Write-Step "Deploying to AKS..."
    
    # Get AKS credentials
    az aks get-credentials --resource-group $ResourceGroup --name $ClusterName --overwrite-existing
    
    # Create namespaces
    kubectl create namespace precisionpath-prod --dry-run=client -o yaml | kubectl apply -f -
    
    # Apply Kubernetes manifests with image registry update
    Write-Step "Applying Kubernetes manifests..."
    
    # Update image references in deployment files
    Get-ChildItem ./kubernetes -Filter *deployment*.yaml | ForEach-Object {
        $content = Get-Content $_.FullName -Raw
        $updatedContent = $content -replace "image: .*/([^:]+)(:[^:]+)?", "image: $RegistryName.azurecr.io/`$1:latest"
        Set-Content $_.FullName -Value $updatedContent
    }
    
    # Apply configuration
    kubectl apply -f ./kubernetes/config.yaml -n precisionpath-prod
    kubectl apply -f ./kubernetes/azure-config.yaml -n precisionpath-prod
    
    # Apply deployments
    kubectl apply -f ./kubernetes/mongodb-statefulset.yaml -n precisionpath-prod
    kubectl apply -f ./kubernetes/ml-statefulset.yaml -n precisionpath-prod
    kubectl apply -f ./kubernetes/backend-deployment.yaml -n precisionpath-prod
    kubectl apply -f ./kubernetes/frontend-deployment.yaml -n precisionpath-prod
    
    # Apply services and ingress
    kubectl apply -f ./kubernetes/ingress.yaml -n precisionpath-prod
    
    # Apply monitoring
    kubectl apply -f ./kubernetes/prometheus.yaml -n precisionpath-prod
    kubectl apply -f ./kubernetes/grafana.yaml -n precisionpath-prod
    
    # Apply cronjobs
    kubectl apply -f ./kubernetes/database-backup-cronjob.yaml -n precisionpath-prod
    kubectl apply -f ./kubernetes/data-retention-cronjob.yaml -n precisionpath-prod
    
    # Wait for deployments to be ready
    Write-Step "Waiting for deployments to be ready..."
    kubectl rollout status deployment/frontend -n precisionpath-prod
    kubectl rollout status deployment/backend -n precisionpath-prod
    kubectl rollout status statefulset/ml-model -n precisionpath-prod
    
    # Get the application URL
    $ingressIP = kubectl get service -n precisionpath-prod -l app=nginx-ingress -o jsonpath='{.items[0].status.loadBalancer.ingress[0].ip}'
    Write-Step "Application deployed successfully!"
    Write-Host "Access your application at http://$ingressIP" -ForegroundColor Green
}

if (-not ($SetupInfrastructure -or $BuildAndPush -or $DeployToAKS)) {
    Write-Host "No action specified. Use -SetupInfrastructure, -BuildAndPush, or -DeployToAKS switches." -ForegroundColor Yellow
    Write-Host "Example: ./deploy-to-azure.ps1 -ResourceGroup 'PrecisionPathAI' -ClusterName 'precisionpath-cluster' -RegistryName 'precisionpathregistry' -SetupInfrastructure -BuildAndPush -DeployToAKS" -ForegroundColor Yellow
}
