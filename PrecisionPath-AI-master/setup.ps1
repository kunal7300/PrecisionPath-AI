# PrecisionPath AI Setup Script for Windows
# This script helps set up the development environment for the PrecisionPath AI platform

# Output styling
$Green = [System.ConsoleColor]::Green
$Yellow = [System.ConsoleColor]::Yellow
$Red = [System.ConsoleColor]::Red
$Cyan = [System.ConsoleColor]::Cyan

function Write-ColorOutput {
    param (
        [string]$Text,
        [System.ConsoleColor]$Color = [System.ConsoleColor]::White
    )
    Write-Host $Text -ForegroundColor $Color
}

function Test-Command {
    param (
        [string]$Command
    )
    
    $oldPreference = $ErrorActionPreference
    $ErrorActionPreference = 'Stop'
    
    try {
        if (Get-Command $Command -ErrorAction Stop) {
            return $true
        }
    } catch {
        return $false
    } finally {
        $ErrorActionPreference = $oldPreference
    }
}

# Display welcome message
Clear-Host
Write-ColorOutput "===============================================" $Cyan
Write-ColorOutput "     PrecisionPath AI - Setup Script" $Cyan
Write-ColorOutput "===============================================" $Cyan
Write-ColorOutput "This script will help you set up the development environment for the PrecisionPath AI platform."
Write-ColorOutput ""

# Check for prerequisites
Write-ColorOutput "Checking prerequisites..." $Yellow

# Check for Docker
$dockerInstalled = Test-Command "docker"
if ($dockerInstalled) {
    Write-ColorOutput "✓ Docker is installed." $Green
} else {
    Write-ColorOutput "✗ Docker is not installed." $Red
    Write-ColorOutput "  Please install Docker Desktop from https://www.docker.com/products/docker-desktop" $Yellow
    Write-ColorOutput "  After installing Docker, please run this script again." $Yellow
    exit 1
}

# Check for Docker Compose (included with Docker Desktop on Windows)
Write-ColorOutput "✓ Docker Compose is included with Docker Desktop." $Green

# Check for Node.js
$nodeInstalled = Test-Command "node"
if ($nodeInstalled) {
    $nodeVersion = (node -v)
    Write-ColorOutput "✓ Node.js $nodeVersion is installed." $Green
    
    # Check for npm
    $npmInstalled = Test-Command "npm"
    if ($npmInstalled) {
        $npmVersion = (npm -v)
        Write-ColorOutput "✓ npm $npmVersion is installed." $Green
    } else {
        Write-ColorOutput "✗ npm is not installed." $Red
        Write-ColorOutput "  npm should be included with Node.js. Please reinstall Node.js." $Yellow
        exit 1
    }
} else {
    Write-ColorOutput "✗ Node.js is not installed." $Red
    Write-ColorOutput "  Please install Node.js from https://nodejs.org/en/download/" $Yellow
    Write-ColorOutput "  After installing Node.js, please run this script again." $Yellow
    exit 1
}

# Check for Python
$pythonInstalled = Test-Command "python"
if ($pythonInstalled) {
    $pythonVersion = (python --version)
    Write-ColorOutput "✓ $pythonVersion is installed." $Green
    
    # Check for pip
    $pipInstalled = Test-Command "pip"
    if ($pipInstalled) {
        $pipVersion = (pip --version)
        Write-ColorOutput "✓ pip is installed." $Green
    } else {
        Write-ColorOutput "✗ pip is not installed." $Red
        Write-ColorOutput "  pip should be included with Python. Please reinstall Python." $Yellow
        exit 1
    }
} else {
    Write-ColorOutput "✗ Python is not installed." $Red
    Write-ColorOutput "  Please install Python from https://www.python.org/downloads/" $Yellow
    Write-ColorOutput "  After installing Python, please run this script again." $Yellow
    exit 1
}

Write-ColorOutput ""
Write-ColorOutput "All prerequisites are installed!" $Green
Write-ColorOutput ""

# Setup options
Write-ColorOutput "Setup Options:" $Yellow
Write-ColorOutput "1. Set up development environment (local setup)"
Write-ColorOutput "2. Run the application with Docker"
Write-ColorOutput "3. Run tests"
Write-ColorOutput "4. Exit"
Write-ColorOutput ""

$option = Read-Host "Select an option (1-4)"

switch ($option) {
    "1" {
        # Set up development environment
        Write-ColorOutput ""
        Write-ColorOutput "Setting up development environment..." $Yellow
        
        # Frontend setup
        Write-ColorOutput "Setting up Frontend..." $Yellow
        Set-Location -Path "frontend"
        
        # Install npm dependencies
        Write-ColorOutput "Installing npm dependencies..."
        npm install
        if ($LASTEXITCODE -eq 0) {
            Write-ColorOutput "✓ npm dependencies installed successfully." $Green
        } else {
            Write-ColorOutput "✗ Failed to install npm dependencies." $Red
            exit 1
        }
        
        Set-Location -Path ".."
        
        # Backend setup
        Write-ColorOutput ""
        Write-ColorOutput "Setting up Backend..." $Yellow
        Set-Location -Path "backend"
        
        # Create Python virtual environment
        Write-ColorOutput "Creating Python virtual environment..."
        python -m venv venv
        if ($LASTEXITCODE -eq 0) {
            Write-ColorOutput "✓ Python virtual environment created successfully." $Green
        } else {
            Write-ColorOutput "✗ Failed to create Python virtual environment." $Red
            exit 1
        }
        
        # Activate virtual environment
        Write-ColorOutput "Activating virtual environment..."
        .\venv\Scripts\Activate.ps1
        
        # Install Python dependencies
        Write-ColorOutput "Installing Python dependencies..."
        pip install -r requirements.txt
        if ($LASTEXITCODE -eq 0) {
            Write-ColorOutput "✓ Python dependencies installed successfully." $Green
        } else {
            Write-ColorOutput "✗ Failed to install Python dependencies." $Red
            exit 1
        }
        
        Set-Location -Path ".."
        
        # ML Model setup
        Write-ColorOutput ""
        Write-ColorOutput "Setting up ML Model..." $Yellow
        Set-Location -Path "ml-model"
        
        # Create Python virtual environment
        Write-ColorOutput "Creating Python virtual environment..."
        python -m venv venv
        if ($LASTEXITCODE -eq 0) {
            Write-ColorOutput "✓ Python virtual environment created successfully." $Green
        } else {
            Write-ColorOutput "✗ Failed to create Python virtual environment." $Red
            exit 1
        }
        
        # Activate virtual environment
        Write-ColorOutput "Activating virtual environment..."
        .\venv\Scripts\Activate.ps1
        
        # Install Python dependencies
        Write-ColorOutput "Installing Python dependencies..."
        pip install -r requirements.txt
        if ($LASTEXITCODE -eq 0) {
            Write-ColorOutput "✓ Python dependencies installed successfully." $Green
        } else {
            Write-ColorOutput "✗ Failed to install Python dependencies." $Red
            exit 1
        }
        
        # Create required directories
        Write-ColorOutput "Creating required directories..."
        New-Item -ItemType Directory -Path "data\models" -Force | Out-Null
        New-Item -ItemType Directory -Path "data\raw" -Force | Out-Null
        New-Item -ItemType Directory -Path "data\processed" -Force | Out-Null
        
        Set-Location -Path ".."
        
        Write-ColorOutput ""
        Write-ColorOutput "Development environment setup complete!" $Green
        Write-ColorOutput ""
        Write-ColorOutput "To start the frontend:" $Yellow
        Write-ColorOutput "  cd frontend" $Cyan
        Write-ColorOutput "  npm start" $Cyan
        Write-ColorOutput ""
        Write-ColorOutput "To start the backend:" $Yellow
        Write-ColorOutput "  cd backend" $Cyan
        Write-ColorOutput "  .\\venv\\Scripts\\Activate.ps1" $Cyan
        Write-ColorOutput "  uvicorn app.main:app --reload --host 0.0.0.0 --port 8000" $Cyan
        Write-ColorOutput ""
        Write-ColorOutput "To start the ML service:" $Yellow
        Write-ColorOutput "  cd ml-model" $Cyan
        Write-ColorOutput "  .\\venv\\Scripts\\Activate.ps1" $Cyan
        Write-ColorOutput "  python -m api.ml_api" $Cyan
        Write-ColorOutput ""
    }
    
    "2" {
        # Run with Docker
        Write-ColorOutput ""
        Write-ColorOutput "Running the application with Docker..." $Yellow
        
        # Build and start Docker containers
        Write-ColorOutput "Building and starting Docker containers..."
        docker-compose up --build -d
        if ($LASTEXITCODE -eq 0) {
            Write-ColorOutput "✓ Docker containers started successfully." $Green
            Write-ColorOutput ""
            Write-ColorOutput "The application is now running:" $Yellow
            Write-ColorOutput "  - Frontend: http://localhost:3000" $Cyan
            Write-ColorOutput "  - Backend API: http://localhost:8000" $Cyan
            Write-ColorOutput "  - ML API: http://localhost:8001" $Cyan
            Write-ColorOutput ""
            Write-ColorOutput "To stop the containers, run:" $Yellow
            Write-ColorOutput "  docker-compose down" $Cyan
            Write-ColorOutput ""
        } else {
            Write-ColorOutput "✗ Failed to start Docker containers." $Red
            exit 1
        }
    }
    
    "3" {
        # Run tests
        Write-ColorOutput ""
        Write-ColorOutput "Running Tests..." $Yellow
        Write-ColorOutput "Select test suite to run:" $Yellow
        Write-ColorOutput "1. Backend tests"
        Write-ColorOutput "2. ML model tests"
        Write-ColorOutput "3. All tests"
        Write-ColorOutput "4. Back to main menu"
        Write-ColorOutput ""
        
        $testOption = Read-Host "Select an option (1-4)"
        
        switch ($testOption) {
            "1" {
                # Run backend tests
                Write-ColorOutput ""
                Write-ColorOutput "Running Backend Tests..." $Yellow
                Set-Location -Path "backend"
                
                # Activate virtual environment if it exists
                if (Test-Path "venv\Scripts\Activate.ps1") {
                    .\venv\Scripts\Activate.ps1
                }
                
                # Run pytest
                pytest
                if ($LASTEXITCODE -eq 0) {
                    Write-ColorOutput "✓ Backend tests completed successfully." $Green
                } else {
                    Write-ColorOutput "✗ Backend tests failed." $Red
                }
                
                Set-Location -Path ".."
            }
            
            "2" {
                # Run ML model tests
                Write-ColorOutput ""
                Write-ColorOutput "Running ML Model Tests..." $Yellow
                Set-Location -Path "ml-model"
                
                # Activate virtual environment if it exists
                if (Test-Path "venv\Scripts\Activate.ps1") {
                    .\venv\Scripts\Activate.ps1
                }
                
                # Run pytest
                pytest
                if ($LASTEXITCODE -eq 0) {
                    Write-ColorOutput "✓ ML model tests completed successfully." $Green
                } else {
                    Write-ColorOutput "✗ ML model tests failed." $Red
                }
                
                Set-Location -Path ".."
            }
            
            "3" {
                # Run all tests
                Write-ColorOutput ""
                Write-ColorOutput "Running Backend Tests..." $Yellow
                Set-Location -Path "backend"
                
                # Activate virtual environment if it exists
                if (Test-Path "venv\Scripts\Activate.ps1") {
                    .\venv\Scripts\Activate.ps1
                }
                
                # Run pytest
                pytest
                $backendTestsPassed = ($LASTEXITCODE -eq 0)
                
                Set-Location -Path ".."
                
                Write-ColorOutput ""
                Write-ColorOutput "Running ML Model Tests..." $Yellow
                Set-Location -Path "ml-model"
                
                # Activate virtual environment if it exists
                if (Test-Path "venv\Scripts\Activate.ps1") {
                    .\venv\Scripts\Activate.ps1
                }
                
                # Run pytest
                pytest
                $mlTestsPassed = ($LASTEXITCODE -eq 0)
                
                Set-Location -Path ".."
                
                Write-ColorOutput ""
                if ($backendTestsPassed -and $mlTestsPassed) {
                    Write-ColorOutput "✓ All tests completed successfully." $Green
                } else {
                    Write-ColorOutput "✗ Some tests failed. Please check the test output above for details." $Red
                }
            }
            
            "4" {
                # Back to main menu
                & $MyInvocation.MyCommand.Path
                exit 0
            }
            
            default {
                Write-ColorOutput "Invalid option. Please try again." $Red
                & $MyInvocation.MyCommand.Path
                exit 0
            }
        }
    }
    
    "4" {
        # Exit
        Write-ColorOutput ""
        Write-ColorOutput "Exiting setup script." $Yellow
        exit 0
    }
    
    default {
        Write-ColorOutput "Invalid option. Please try again." $Red
        & $MyInvocation.MyCommand.Path
        exit 0
    }
}

Write-ColorOutput ""
Write-ColorOutput "Setup completed successfully!" $Green
Write-ColorOutput "For more information, please refer to the documentation:" $Yellow
Write-ColorOutput "  - User Guide: docs/user_guide.md" $Cyan
Write-ColorOutput "  - Developer Guide: docs/developer_guide.md" $Cyan
Write-ColorOutput "  - API Documentation: docs/api_documentation.md" $Cyan
Write-ColorOutput ""
