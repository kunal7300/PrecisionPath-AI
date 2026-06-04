import os
from pathlib import Path
import shutil
import uuid
import aiofiles
from typing import List, Dict, Any, BinaryIO, Optional
import boto3
from botocore.exceptions import ClientError
import logging
from fastapi import UploadFile

from ..core.config import settings

# Configure logging
logger = logging.getLogger(__name__)

class StorageService:
    """
    Service for handling file storage operations
    """
    
    def __init__(self):
        self.storage_type = settings.STORAGE_TYPE
        
        # Set up local storage path
        if self.storage_type == "local":
            self.base_path = settings.LOCAL_STORAGE_PATH
            os.makedirs(self.base_path, exist_ok=True)
        
        # Initialize cloud storage if configured
        elif self.storage_type == "s3":
            self.s3_client = boto3.client(
                's3',
                aws_access_key_id=settings.AWS_ACCESS_KEY_ID,
                aws_secret_access_key=settings.AWS_SECRET_ACCESS_KEY,
                region_name=settings.AWS_REGION
            )
            self.s3_bucket = settings.AWS_S3_BUCKET
    
    async def upload_files(self, files: List[UploadFile], destination_path: str) -> List[str]:
        """
        Upload files to storage
        
        Args:
            files: List of uploaded files
            destination_path: Path where files should be stored
            
        Returns:
            List of file paths
        """
        file_paths = []
        
        # Handle based on storage type
        if self.storage_type == "local":
            file_paths = await self._upload_local(files, destination_path)
        elif self.storage_type == "s3":
            file_paths = await self._upload_s3(files, destination_path)
        else:
            logger.error(f"Unsupported storage type: {self.storage_type}")
            raise ValueError(f"Unsupported storage type: {self.storage_type}")
        
        return file_paths
    
    async def upload_result_files(self, files: List[Dict[str, Any]], destination_path: str) -> List[str]:
        """
        Upload result files (visualizations, reports) to storage
        
        Args:
            files: List of file objects with 'filename' and 'content'
            destination_path: Path where files should be stored
            
        Returns:
            List of file paths
        """
        file_paths = []
        
        # Handle based on storage type
        if self.storage_type == "local":
            file_paths = await self._upload_local_result_files(files, destination_path)
        elif self.storage_type == "s3":
            file_paths = await self._upload_s3_result_files(files, destination_path)
        else:
            logger.error(f"Unsupported storage type: {self.storage_type}")
            raise ValueError(f"Unsupported storage type: {self.storage_type}")
        
        return file_paths
    
    async def _upload_local(self, files: List[UploadFile], destination_path: str) -> List[str]:
        """
        Upload files to local storage
        
        Args:
            files: List of uploaded files
            destination_path: Path where files should be stored
            
        Returns:
            List of file paths
        """
        saved_paths = []
        
        # Create destination directory if it doesn't exist
        full_dest_path = os.path.join(self.base_path, destination_path)
        os.makedirs(full_dest_path, exist_ok=True)
        
        for file in files:
            # Generate unique filename
            filename = f"{uuid.uuid4().hex}_{file.filename}"
            file_path = os.path.join(full_dest_path, filename)
            
            # Save file
            async with aiofiles.open(file_path, 'wb') as out_file:
                content = await file.read()
                await out_file.write(content)
            
            # Reset file position for potential reuse
            await file.seek(0)
            
            saved_paths.append(file_path)
        
        return saved_paths
    
    async def _upload_s3(self, files: List[UploadFile], destination_path: str) -> List[str]:
        """
        Upload files to S3 storage
        
        Args:
            files: List of uploaded files
            destination_path: Path where files should be stored
            
        Returns:
            List of S3 URLs
        """
        saved_paths = []
        
        for file in files:
            # Generate unique filename
            filename = f"{uuid.uuid4().hex}_{file.filename}"
            s3_key = f"{destination_path}/{filename}"
            
            # Read file content
            content = await file.read()
            
            # Upload to S3
            try:
                self.s3_client.put_object(
                    Bucket=self.s3_bucket,
                    Key=s3_key,
                    Body=content
                )
                
                # Generate S3 URL
                url = f"https://{self.s3_bucket}.s3.amazonaws.com/{s3_key}"
                saved_paths.append(url)
                
                # Reset file position for potential reuse
                await file.seek(0)
                
            except ClientError as e:
                logger.error(f"Error uploading to S3: {str(e)}")
                raise
                
        return saved_paths
    
    async def _upload_local_result_files(self, files: List[Dict[str, Any]], destination_path: str) -> List[str]:
        """
        Upload result files to local storage
        
        Args:
            files: List of file objects with 'filename' and 'content'
            destination_path: Path where files should be stored
            
        Returns:
            List of file paths
        """
        saved_paths = []
        
        # Create destination directory if it doesn't exist
        full_dest_path = os.path.join(self.base_path, destination_path)
        os.makedirs(full_dest_path, exist_ok=True)
        
        for file in files:
            file_path = os.path.join(full_dest_path, file['filename'])
            
            # Save file
            async with aiofiles.open(file_path, 'wb') as out_file:
                await out_file.write(file['content'])
            
            saved_paths.append(file_path)
        
        return saved_paths
    
    async def _upload_s3_result_files(self, files: List[Dict[str, Any]], destination_path: str) -> List[str]:
        """
        Upload result files to S3 storage
        
        Args:
            files: List of file objects with 'filename' and 'content'
            destination_path: Path where files should be stored
            
        Returns:
            List of S3 URLs
        """
        saved_paths = []
        
        for file in files:
            s3_key = f"{destination_path}/{file['filename']}"
            
            # Upload to S3
            try:
                self.s3_client.put_object(
                    Bucket=self.s3_bucket,
                    Key=s3_key,
                    Body=file['content']
                )
                
                # Generate S3 URL
                url = f"https://{self.s3_bucket}.s3.amazonaws.com/{s3_key}"
                saved_paths.append(url)
                
            except ClientError as e:
                logger.error(f"Error uploading to S3: {str(e)}")
                raise
                
        return saved_paths
    
    def get_file_url(self, file_path: str) -> str:
        """
        Get URL for accessing a file
        
        Args:
            file_path: Path to the file
            
        Returns:
            URL for accessing the file
        """
        # For local storage, return a relative path
        if self.storage_type == "local":
            # Convert absolute path to relative URL
            try:
                rel_path = os.path.relpath(
                    file_path, 
                    self.base_path
                )
                return f"/storage/{rel_path}"
            except:
                return f"/storage/{os.path.basename(file_path)}"
        
        # For S3 storage, return the S3 URL
        return file_path

# Helper functions
async def store_scan_files(files: List[UploadFile], scan_id: str) -> List[str]:
    """
    Store uploaded scan files
    
    Args:
        files: List of uploaded files
        scan_id: ID of the scan
        
    Returns:
        List of file paths
    """
    storage_service = StorageService()
    return await storage_service.upload_files(files, f"scans/{scan_id}")

async def store_result_files(files: List[Dict[str, Any]], scan_id: str) -> List[str]:
    """
    Store result files (visualizations, reports)
    
    Args:
        files: List of file objects (path, content)
        scan_id: ID of the scan
        
    Returns:
        List of file paths
    """
    storage_service = StorageService()
    return await storage_service.upload_result_files(files, f"results/{scan_id}")

def get_file_url(file_path: str) -> str:
    """
    Get URL for accessing a file
    
    Args:
        file_path: Path to the file
        
    Returns:
        URL for accessing the file
    """
    storage_service = StorageService()
    return storage_service.get_file_url(file_path)
