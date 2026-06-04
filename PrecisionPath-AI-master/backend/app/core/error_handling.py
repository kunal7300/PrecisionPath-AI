"""
Error Handling Module for PrecisionPath AI

This module provides centralized error handling and fallback strategies for the application.
It includes custom exception classes, error handlers, and utilities for graceful degradation.
"""

import logging
import time
from typing import Any, Dict, List, Optional, Type, Union, Callable
from functools import wraps

from fastapi import HTTPException, Request, Response, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import ValidationError

from app.core.config import get_settings

# Configure logging
logger = logging.getLogger(__name__)


# Custom exception classes
class PrecisionPathException(Exception):
    """Base exception for all application-specific exceptions."""
    
    def __init__(self, message: str, status_code: int = 500, details: Optional[Dict[str, Any]] = None):
        self.message = message
        self.status_code = status_code
        self.details = details or {}
        super().__init__(self.message)


class NotFoundException(PrecisionPathException):
    """Exception raised when a requested resource is not found."""
    
    def __init__(self, message: str = "Resource not found", details: Optional[Dict[str, Any]] = None):
        super().__init__(message=message, status_code=status.HTTP_404_NOT_FOUND, details=details)


class UnauthorizedException(PrecisionPathException):
    """Exception raised for authentication failures."""
    
    def __init__(self, message: str = "Authentication required", details: Optional[Dict[str, Any]] = None):
        super().__init__(message=message, status_code=status.HTTP_401_UNAUTHORIZED, details=details)


class ForbiddenException(PrecisionPathException):
    """Exception raised for authorization failures."""
    
    def __init__(self, message: str = "Permission denied", details: Optional[Dict[str, Any]] = None):
        super().__init__(message=message, status_code=status.HTTP_403_FORBIDDEN, details=details)


class BadRequestException(PrecisionPathException):
    """Exception raised for invalid request data."""
    
    def __init__(self, message: str = "Invalid request", details: Optional[Dict[str, Any]] = None):
        super().__init__(message=message, status_code=status.HTTP_400_BAD_REQUEST, details=details)


class ServiceUnavailableException(PrecisionPathException):
    """Exception raised when a dependent service is unavailable."""
    
    def __init__(self, message: str = "Service temporarily unavailable", details: Optional[Dict[str, Any]] = None):
        super().__init__(message=message, status_code=status.HTTP_503_SERVICE_UNAVAILABLE, details=details)


class StorageException(PrecisionPathException):
    """Exception raised for storage service errors."""
    
    def __init__(self, message: str = "Storage service error", details: Optional[Dict[str, Any]] = None):
        super().__init__(message=message, status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, details=details)


class BackupException(PrecisionPathException):
    """Exception raised for database backup and restore operations."""
    
    def __init__(self, message: str = "Backup operation failed", details: Optional[Dict[str, Any]] = None):
        super().__init__(message=message, status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, details=details)


class MLServiceException(PrecisionPathException):
    """Exception raised for ML service errors."""
    
    def __init__(self, message: str = "ML service error", details: Optional[Dict[str, Any]] = None):
        super().__init__(message=message, status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, details=details)


# Error handlers
async def precision_path_exception_handler(request: Request, exc: PrecisionPathException) -> JSONResponse:
    """Handler for PrecisionPathException instances."""
    logger.error(
        f"PrecisionPathException: {exc.message}",
        extra={
            "path": request.url.path,
            "method": request.method,
            "status_code": exc.status_code,
            "details": exc.details
        }
    )
    
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "error": True,
            "message": exc.message,
            "details": exc.details,
            "timestamp": time.time(),
            "path": request.url.path,
        }
    )


async def http_exception_handler(request: Request, exc: HTTPException) -> JSONResponse:
    """Handler for FastAPI HTTPException instances."""
    logger.error(
        f"HTTPException: {exc.detail}",
        extra={
            "path": request.url.path,
            "method": request.method,
            "status_code": exc.status_code
        }
    )
    
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "error": True,
            "message": str(exc.detail),
            "timestamp": time.time(),
            "path": request.url.path,
        },
        headers=exc.headers
    )


async def validation_exception_handler(request: Request, exc: RequestValidationError) -> JSONResponse:
    """Handler for request validation errors."""
    errors = []
    for error in exc.errors():
        error_msg = {
            "loc": error["loc"],
            "msg": error["msg"],
            "type": error["type"]
        }
        errors.append(error_msg)
    
    logger.warning(
        "Validation error",
        extra={
            "path": request.url.path,
            "method": request.method,
            "errors": errors
        }
    )
    
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content={
            "error": True,
            "message": "Validation error",
            "details": {"errors": errors},
            "timestamp": time.time(),
            "path": request.url.path,
        }
    )


async def internal_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    """Handler for unhandled exceptions."""
    logger.exception(
        f"Unhandled exception: {str(exc)}",
        extra={
            "path": request.url.path,
            "method": request.method
        }
    )
    
    # In production, don't expose internal error details
    settings = get_settings()
    if settings.ENVIRONMENT.lower() == "production":
        message = "Internal server error"
        details = {}
    else:
        message = str(exc)
        details = {"traceback": str(exc.__traceback__)}
    
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={
            "error": True,
            "message": message,
            "details": details,
            "timestamp": time.time(),
            "path": request.url.path,
        }
    )


# Retry and fallback decorators
def retry(
    max_retries: int = 3,
    delay: float = 1.0,
    backoff_factor: float = 2.0,
    exceptions: Union[Type[Exception], List[Type[Exception]]] = Exception
) -> Callable:
    """
    Retry decorator for functions that might fail temporarily.
    
    Args:
        max_retries: Maximum number of retries
        delay: Initial delay between retries in seconds
        backoff_factor: Factor by which the delay increases with each retry
        exceptions: Exception or list of exceptions to catch and retry
    
    Returns:
        Decorated function with retry logic
    """
    def decorator(func: Callable) -> Callable:
        @wraps(func)
        async def wrapper(*args: Any, **kwargs: Any) -> Any:
            last_exception = None
            current_delay = delay
            
            for attempt in range(max_retries + 1):
                try:
                    if attempt > 0:
                        logger.info(
                            f"Retry attempt {attempt} for {func.__name__}",
                            extra={"delay": current_delay}
                        )
                    
                    if asyncio.iscoroutinefunction(func):
                        return await func(*args, **kwargs)
                    else:
                        return func(*args, **kwargs)
                
                except exceptions as e:
                    last_exception = e
                    logger.warning(
                        f"Retry exception in {func.__name__}: {str(e)}",
                        extra={"attempt": attempt, "max_retries": max_retries}
                    )
                    
                    if attempt >= max_retries:
                        logger.error(
                            f"Max retries reached for {func.__name__}",
                            exc_info=True
                        )
                        raise
                    
                    # Wait before next retry with exponential backoff
                    await asyncio.sleep(current_delay)
                    current_delay *= backoff_factor
            
            # This should never happen, but just in case
            raise last_exception or Exception(f"Failed after {max_retries} retries")
        
        return wrapper
    
    return decorator


def with_fallback(fallback_function: Callable, exceptions: Union[Type[Exception], List[Type[Exception]]] = Exception) -> Callable:
    """
    Decorator to provide fallback functionality when a function fails.
    
    Args:
        fallback_function: Function to call if primary function fails
        exceptions: Exception or list of exceptions to catch and trigger fallback
    
    Returns:
        Decorated function with fallback logic
    """
    def decorator(func: Callable) -> Callable:
        @wraps(func)
        async def wrapper(*args: Any, **kwargs: Any) -> Any:
            try:
                if asyncio.iscoroutinefunction(func):
                    return await func(*args, **kwargs)
                else:
                    return func(*args, **kwargs)
            except exceptions as e:
                logger.warning(
                    f"Function {func.__name__} failed, using fallback: {str(e)}",
                    exc_info=True
                )
                
                if asyncio.iscoroutinefunction(fallback_function):
                    return await fallback_function(*args, **kwargs, error=e)
                else:
                    return fallback_function(*args, **kwargs, error=e)
        
        return wrapper
    
    return decorator


# Import missing module
import asyncio
