from fastapi import FastAPI, UploadFile, File, Form, HTTPException, BackgroundTasks, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import Response
from typing import List, Dict, Any
import shutil
import os
import time
from pathlib import Path
import uuid
import logging
from prometheus_client import Counter, Histogram, Gauge, generate_latest, CONTENT_TYPE_LATEST

# Import model classes
from ..models.lung_nodule_detector import LungNoduleDetector
from ..models.brain_tumor_detector import BrainTumorDetector
from ..preprocessing.dicom_processor import process_dicom_files
from ..inference.predictor import predict_scan, generate_report

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

# Define Prometheus metrics
ML_MODEL_INFERENCE_COUNTER = Counter(
    'ml_model_inference_total', 
    'Total number of ML model inferences', 
    ['model_type', 'model_name']
)

ML_MODEL_INFERENCE_TIME = Histogram(
    'ml_model_inference_seconds', 
    'ML model inference time in seconds',
    ['model_type', 'model_name']
)

ML_MODEL_ACCURACY = Gauge(
    'ml_model_accuracy', 
    'Model accuracy as measured on validation set',
    ['model']
)

ML_MODEL_GPU_MEMORY = Gauge(
    'ml_model_gpu_memory_bytes', 
    'GPU memory used by ML model',
    ['model']
)

# Middleware to time requests
class TimingMiddleware:
    async def __call__(self, request: Request, call_next):
        start_time = time.time()
        response = await call_next(request)
        process_time = time.time() - start_time
        response.headers["X-Process-Time"] = str(process_time)
        return response

# Create FastAPI app
app = FastAPI(
    title="PrecisionPath AI ML API",
    description="API for medical image analysis",
    version="1.0.0",
)

# Set up CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, restrict this to allowed domains
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Add timing middleware
app.middleware("http")(TimingMiddleware())

# Model instances
models = {
    "lung": LungNoduleDetector(model_path="models/lung_nodule_model.h5"),
    "brain": BrainTumorDetector(model_path="models/brain_tumor_model.h5"),
}

@app.get("/")
def health_check() -> Dict[str, str]:
    """
    Health check endpoint
    """
    return {"status": "healthy", "message": "ML API is running"}

@app.post("/predict")
async def predict(
    files: List[UploadFile] = File(...),
    scan_type: str = Form(...),
    scan_id: str = Form(...),
    background_tasks: BackgroundTasks = None
) -> Dict[str, Any]:
    """
    Process medical images and make predictions
    """
    try:
        # Create temporary directory for uploaded files
        temp_dir = Path(f"temp/{scan_id}")
        temp_dir.mkdir(parents=True, exist_ok=True)
        
        # Save uploaded files
        file_paths = []
        for file in files:
            file_path = temp_dir / file.filename
            with file_path.open("wb") as buffer:
                shutil.copyfileobj(file.file, buffer)
            file_paths.append(str(file_path))
        
        # Process DICOM files
        processed_data = await process_dicom_files(file_paths)
        
        # Select appropriate model
        if scan_type not in models:
            raise HTTPException(
                status_code=400,
                detail=f"Unsupported scan type: {scan_type}"
            )
          model = models[scan_type]
        model_name = model.__class__.__name__
        
        # Record metrics for inference
        ML_MODEL_INFERENCE_COUNTER.labels(
            model_type=scan_type,
            model_name=model_name
        ).inc()
        
        # Time the prediction
        start_time = time.time()
        
        # Make predictions
        prediction_results = await predict_scan(model, processed_data)
        
        # Record inference time
        inference_time = time.time() - start_time
        ML_MODEL_INFERENCE_TIME.labels(
            model_type=scan_type,
            model_name=model_name
        ).observe(inference_time)
        
        # Generate report in background
        if background_tasks:
            background_tasks.add_task(
                generate_report,
                prediction_results,
                scan_id
            )
        
        # Return results
        return {
            "scan_id": scan_id,
            "findings": prediction_results["findings"],
            "image_url": f"/storage/results/{scan_id}/visualization.png",
            "result_path": f"/storage/results/{scan_id}/report.pdf"
        }
    except Exception as e:
        logging.error(f"Error processing scan: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail=f"Error processing scan: {str(e)}"
        )
    finally:
        # Cleanup temporary files (in a real system, this would be done after background tasks)
        # shutil.rmtree(temp_dir, ignore_errors=True)
        pass

@app.get("/models")
def list_models() -> Dict[str, List[str]]:
    """
    List available models
    """
    return {
        "models": list(models.keys())
    }

@app.get("/health")
def health_check():
    """
    Health check endpoint
    """
    return {
        "status": "healthy",
        "version": "1.0.0",
        "models": list(models.keys())
    }

@app.get("/metrics")
def metrics():
    """
    Prometheus metrics endpoint
    """
    # Set reference accuracy values
    # In a real app, these would come from model evaluation
    ML_MODEL_ACCURACY.labels(model="lung").set(0.92)
    ML_MODEL_ACCURACY.labels(model="brain").set(0.89)
    
    # Return metrics
    return Response(
        content=generate_latest(),
        media_type=CONTENT_TYPE_LATEST
    )

@app.get("/model/{model_name}/stats")
def model_stats(model_name: str):
    """
    Get statistics about a specific model
    """
    if model_name not in models:
        raise HTTPException(
            status_code=404,
            detail=f"Model not found: {model_name}"
        )
    
    model = models[model_name]
    
    # In a production system, these would be actual metrics
    return {
        "name": model_name,
        "version": "1.0.0",
        "accuracy": 0.92 if model_name == "lung" else 0.89,
        "last_updated": "2025-06-01",
        "input_shape": [224, 224, 3],
        "framework": "TensorFlow 2.13.0"
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("ml_api:app", host="0.0.0.0", port=8001, reload=True)
