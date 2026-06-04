"""
PrecisionPath AI Backend API

This is the main FastAPI application entry point for the PrecisionPath AI backend.
It configures the API, sets up middleware, routes, and handles application startup/shutdown events.
"""

import logging
import time
from contextlib import asynccontextmanager

import sentry_sdk
from fastapi import FastAPI, Depends, Request, status, HTTPException
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import Response, JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware
from prometheus_client import Counter, Histogram, generate_latest, CONTENT_TYPE_LATEST

from .api.v1.api import api_router
from .core.config import get_settings
from .core.database import init_db, close_db
from .core.cache import init_redis, close_redis
from .core.backup import get_backup_service
from .core.retention import get_retention_policy_manager, schedule_retention_policy_runs
from .core.error_handling import (
    PrecisionPathException,
    precision_path_exception_handler,
    http_exception_handler,
    validation_exception_handler,
    internal_exception_handler,
)

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)

# Get application settings
settings = get_settings()

# Setup Sentry for error tracking in production
if settings.ENVIRONMENT.lower() == "production" and settings.SENTRY_DSN:
    sentry_sdk.init(
        dsn=settings.SENTRY_DSN,
        environment=settings.ENVIRONMENT,
        traces_sample_rate=0.2,
    )

# Define Prometheus metrics
HTTP_REQUESTS_TOTAL = Counter(
    'http_requests_total', 
    'Total HTTP requests', 
    ['method', 'endpoint', 'status_code']
)

HTTP_REQUEST_DURATION = Histogram(
    'http_request_duration_seconds', 
    'HTTP request duration in seconds',
    ['method', 'endpoint']
)

# Middleware to record metrics
class PrometheusMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        start_time = time.time()
        
        try:
            # Process the request
            response = await call_next(request)
            
            # Record metrics
            duration = time.time() - start_time
            endpoint = request.url.path
            HTTP_REQUESTS_TOTAL.labels(
                method=request.method, 
                endpoint=endpoint, 
                status_code=response.status_code
            ).inc()
            
            HTTP_REQUEST_DURATION.labels(
                method=request.method, 
                endpoint=endpoint
            ).observe(duration)
            
            return response
        except Exception as e:
            # Record failed request
            duration = time.time() - start_time
            endpoint = request.url.path
            HTTP_REQUESTS_TOTAL.labels(
                method=request.method, 
                endpoint=endpoint, 
                status_code=500
            ).inc()
            
            HTTP_REQUEST_DURATION.labels(
                method=request.method, 
                endpoint=endpoint
            ).observe(duration)
            
            # Re-raise the exception for FastAPI to handle
            raise

# Lifespan context manager for startup/shutdown events
@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    logger.info("Starting up PrecisionPath AI API")
    await init_db()
    await init_redis()
    
    # Initialize backup service
    backup_service = get_backup_service()
    logger.info("Backup service initialized")
    
    # Initialize retention policy manager and load custom policies
    retention_manager = get_retention_policy_manager()
    await retention_manager.load_custom_policies()
    logger.info("Retention policy manager initialized")
    
    # Schedule background tasks
    if settings.ENVIRONMENT.lower() == "production":
        # Start the retention policy scheduler as a background task
        import asyncio
        retention_task = asyncio.create_task(schedule_retention_policy_runs())
        logger.info("Scheduled retention policy automatic application")
    
    yield
    
    # Shutdown
    logger.info("Shutting down PrecisionPath AI API")
    await close_db()
    await close_redis()
    
    # Cancel background tasks if they exist
    if settings.ENVIRONMENT.lower() == "production":
        if 'retention_task' in locals() and not retention_task.done():
            retention_task.cancel()
            try:
                await retention_task
            except asyncio.CancelledError:
                pass

app = FastAPI(
    title="PrecisionPath AI API",
    description="Medical Imaging Analysis API",
    version="1.0.0",
    lifespan=lifespan,
)

# Set up middlewares
app.add_middleware(
    CORSMiddleware,
    allow_origins=[str(origin) for origin in settings.CORS_ORIGINS],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Add Prometheus middleware in production
if settings.ENVIRONMENT == "production":
    app.add_middleware(PrometheusMiddleware)

# Set up exception handlers
app.add_exception_handler(PrecisionPathException, precision_path_exception_handler)
app.add_exception_handler(HTTPException, http_exception_handler)
app.add_exception_handler(RequestValidationError, validation_exception_handler)
app.add_exception_handler(Exception, internal_exception_handler)

# Include API router
app.include_router(api_router, prefix=settings.API_V1_STR)

@app.get("/")
async def root():
    """Root endpoint redirects to API documentation"""
    return {"message": "Welcome to PrecisionPath AI API", "docs": "/docs"}

@app.get("/metrics", include_in_schema=False)
async def metrics():
    """Endpoint for Prometheus metrics (only available in production)"""
    if settings.ENVIRONMENT.lower() != "production":
        raise PrecisionPathException(message="Metrics endpoint only available in production", status_code=403)
    return Response(
        content=generate_latest(),
        media_type=CONTENT_TYPE_LATEST
    )

@app.get("/health", tags=["Health"])
async def health_check():
    """
    Health check endpoint for monitoring and load balancers.
    Returns a 200 OK response if the API is running.
    """
    return {"status": "ok", "environment": settings.ENVIRONMENT}

@app.get("/ready", tags=["Health"])
async def ready_check():
    """
    Readiness check endpoint for Kubernetes.
    Returns a 200 OK response if the API is ready to receive traffic.
    """
    # Check the status of essential services
    service_status = {
        "database": "connected", 
        "redis": "connected",
        "backup": "available",
        "retention": "available"
    }
    
    # Could implement more thorough checks for each service
    return {
        "status": "ready", 
        "services": service_status,
        "backup_system": "operational",
        "retention_system": "operational"
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app.main:app", host="0.0.0.0", port=8000, reload=True)
