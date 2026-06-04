from typing import List
from pydantic import BaseSettings, AnyHttpUrl, validator
import os
import secrets
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

class Settings(BaseSettings):
    # API Configuration
    API_V1_STR: str = "/api/v1"
    PROJECT_NAME: str = "PrecisionPath AI"
    ENVIRONMENT: str = os.getenv("ENVIRONMENT", "development")
    
    # CORS
    CORS_ORIGINS: List[AnyHttpUrl] = [
        "http://localhost:3000",
        "http://localhost:5173",
        "https://precisionpath.ai"
    ]
    
    # Database
    DATABASE_URL: str = os.getenv("DATABASE_URL", "postgresql://postgres:postgres@localhost:5432/precisionpath")
    
    # Security
    SECRET_KEY: str = os.getenv("SECRET_KEY", secrets.token_urlsafe(32))
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30  # 30 minutes for production
    
    @validator("SECRET_KEY")
    def validate_secret_key(cls, v, values):
        """Validate that the secret key is secure in production."""
        if values.get("ENVIRONMENT") == "production" and v == secrets.token_urlsafe(32):
            raise ValueError("SECRET_KEY must be explicitly set in production")
        return v
      # Storage - Common settings
    STORAGE_TYPE: str = os.getenv("STORAGE_TYPE", "local")  # "local", "s3", "azure"
    SERVER_HOST: str = os.getenv("SERVER_HOST", "http://localhost:8000")
    
    # Local Storage Settings
    LOCAL_STORAGE_PATH: str = os.getenv("LOCAL_STORAGE_PATH", "./storage")
    
    # AWS S3 Storage Settings
    S3_BUCKET_NAME: str = os.getenv("S3_BUCKET_NAME", "precisionpath-scans")
    AWS_ACCESS_KEY_ID: str = os.getenv("AWS_ACCESS_KEY_ID", "")
    AWS_SECRET_ACCESS_KEY: str = os.getenv("AWS_SECRET_ACCESS_KEY", "")
    AWS_REGION: str = os.getenv("AWS_REGION", "us-east-1")
    S3_ENDPOINT_URL: str = os.getenv("S3_ENDPOINT_URL", None)  # For custom S3 endpoints
    S3_PREFIX: str = os.getenv("S3_PREFIX", "")  # Optional prefix for files
    
    # Azure Blob Storage Settings
    AZURE_STORAGE_CONNECTION_STRING: str = os.getenv("AZURE_STORAGE_CONNECTION_STRING", "")
    AZURE_CONTAINER_NAME: str = os.getenv("AZURE_CONTAINER_NAME", "precisionpath-scans")
    AZURE_BLOB_PREFIX: str = os.getenv("AZURE_BLOB_PREFIX", "")
    
    # ML Model service
    ML_SERVICE_URL: str = os.getenv("ML_SERVICE_URL", "http://localhost:8001")
      # Email
    SMTP_HOST: str = os.getenv("SMTP_HOST", "")
    SMTP_PORT: int = int(os.getenv("SMTP_PORT", "587"))
    SMTP_USER: str = os.getenv("SMTP_USER", "")
    SMTP_PASSWORD: str = os.getenv("SMTP_PASSWORD", "")
    EMAILS_FROM_EMAIL: str = os.getenv("EMAILS_FROM_EMAIL", "info@precisionpath.ai")
    EMAILS_FROM_NAME: str = os.getenv("EMAILS_FROM_NAME", "PrecisionPath AI")
    
    # Backup and Disaster Recovery Settings
    MONGODB_URL: str = os.getenv("MONGODB_URL", "mongodb://localhost:27017/precisionpath")
    BACKUP_PATH: str = os.getenv("BACKUP_PATH", "./backups")
    AUTOMATED_BACKUP_ENABLED: bool = os.getenv("AUTOMATED_BACKUP_ENABLED", "true").lower() == "true"
    BACKUP_HOUR: int = int(os.getenv("BACKUP_HOUR", "2"))  # Hour of day (0-23) to run backups
    BACKUP_RETENTION_DAYS: int = int(os.getenv("BACKUP_RETENTION_DAYS", "30"))
    
    # Data Retention Settings
    DATA_RETENTION_ENABLED: bool = os.getenv("DATA_RETENTION_ENABLED", "true").lower() == "true"
    SCAN_IMAGES_RETENTION_DAYS: int = int(os.getenv("SCAN_IMAGES_RETENTION_DAYS", "2555"))  # 7 years
    REPORTS_RETENTION_DAYS: int = int(os.getenv("REPORTS_RETENTION_DAYS", "2555"))  # 7 years
    ANALYSIS_RESULTS_RETENTION_DAYS: int = int(os.getenv("ANALYSIS_RESULTS_RETENTION_DAYS", "2555"))  # 7 years
    USER_DATA_RETENTION_DAYS: int = int(os.getenv("USER_DATA_RETENTION_DAYS", "1825"))  # 5 years
    SYSTEM_LOGS_RETENTION_DAYS: int = int(os.getenv("SYSTEM_LOGS_RETENTION_DAYS", "1095"))  # 3 years
    
    # Redis Cache Settings (used for backup and retention job tracking)
    REDIS_HOST: str = os.getenv("REDIS_HOST", "localhost")
    REDIS_PORT: int = int(os.getenv("REDIS_PORT", "6379"))
    REDIS_PASSWORD: str = os.getenv("REDIS_PASSWORD", "")
    REDIS_DB: int = int(os.getenv("REDIS_DB", "0"))
    
    class Config:
        case_sensitive = True

settings = Settings()
