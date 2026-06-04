"""
Storage Service Abstraction Layer

This module provides a unified interface for storing and retrieving files
across different storage backends including:
- Local filesystem
- Amazon S3
- Azure Blob Storage

Usage:
    from app.core.storage import get_storage_service
    
    # Get configured storage service
    storage = get_storage_service()
    
    # Store a file
    file_path = storage.store_file(file_data, "patient_scans/123/scan1.dcm")
    
    # Get a file
    file_data = storage.get_file("patient_scans/123/scan1.dcm")
    
    # Get a shareable URL (time-limited if supported)
    url = storage.get_url("patient_scans/123/scan1.dcm", expires_in=3600)
"""

import os
import shutil
from abc import ABC, abstractmethod
from datetime import datetime, timedelta
from pathlib import Path
from typing import BinaryIO, List, Optional, Union

from fastapi import UploadFile
from app.core.config import get_settings

# Type for file data
FileData = Union[bytes, BinaryIO, UploadFile]


class StorageService(ABC):
    """Abstract base class for storage services."""
    
    @abstractmethod
    async def store_file(
        self, 
        file_data: FileData, 
        destination_path: str, 
        content_type: Optional[str] = None
    ) -> str:
        """
        Store a file at the specified path.
        
        Args:
            file_data: The file data to store (bytes, file-like object, or UploadFile)
            destination_path: The path where the file should be stored
            content_type: Optional MIME type of the file
            
        Returns:
            str: The path or identifier where the file was stored
        """
        pass
    
    @abstractmethod
    async def get_file(self, file_path: str) -> bytes:
        """
        Retrieve a file's contents.
        
        Args:
            file_path: The path of the file to retrieve
            
        Returns:
            bytes: The file contents
            
        Raises:
            FileNotFoundError: If the file doesn't exist
        """
        pass
    
    @abstractmethod
    async def delete_file(self, file_path: str) -> bool:
        """
        Delete a file.
        
        Args:
            file_path: The path of the file to delete
            
        Returns:
            bool: True if the file was deleted, False if it didn't exist
        """
        pass
    
    @abstractmethod
    async def file_exists(self, file_path: str) -> bool:
        """
        Check if a file exists.
        
        Args:
            file_path: The path of the file to check
            
        Returns:
            bool: True if the file exists, False otherwise
        """
        pass
    
    @abstractmethod
    async def list_files(self, directory_path: str) -> List[str]:
        """
        List files in a directory.
        
        Args:
            directory_path: The directory path to list
            
        Returns:
            List[str]: A list of file paths
        """
        pass
    
    @abstractmethod
    def get_url(self, file_path: str, expires_in: int = 3600) -> str:
        """
        Get a URL that can be used to access the file.
        
        Args:
            file_path: The path of the file
            expires_in: The number of seconds the URL should be valid for
            
        Returns:
            str: The URL
        """
        pass


class LocalStorageService(StorageService):
    """Storage service that uses the local filesystem."""
    
    def __init__(self, base_path: str):
        self.base_path = Path(base_path)
        # Create base directory if it doesn't exist
        os.makedirs(self.base_path, exist_ok=True)
    
    def _get_full_path(self, file_path: str) -> Path:
        """Convert a storage path to a full filesystem path."""
        # Ensure the path doesn't escape the base directory
        normalized_path = os.path.normpath(file_path)
        if normalized_path.startswith('..'):
            raise ValueError(f"Invalid file path: {file_path}")
        
        return self.base_path / normalized_path
    
    async def store_file(
        self, 
        file_data: FileData, 
        destination_path: str, 
        content_type: Optional[str] = None
    ) -> str:
        """Store a file in the local filesystem."""
        full_path = self._get_full_path(destination_path)
        
        # Create parent directories if they don't exist
        os.makedirs(os.path.dirname(full_path), exist_ok=True)
        
        # Handle different types of file data
        if isinstance(file_data, bytes):
            with open(full_path, 'wb') as f:
                f.write(file_data)
        elif isinstance(file_data, UploadFile):
            with open(full_path, 'wb') as f:
                shutil.copyfileobj(file_data.file, f)
        else:
            with open(full_path, 'wb') as f:
                shutil.copyfileobj(file_data, f)
        
        return destination_path
    
    async def get_file(self, file_path: str) -> bytes:
        """Retrieve a file from the local filesystem."""
        full_path = self._get_full_path(file_path)
        
        if not os.path.exists(full_path):
            raise FileNotFoundError(f"File not found: {file_path}")
        
        with open(full_path, 'rb') as f:
            return f.read()
    
    async def delete_file(self, file_path: str) -> bool:
        """Delete a file from the local filesystem."""
        full_path = self._get_full_path(file_path)
        
        if not os.path.exists(full_path):
            return False
        
        os.remove(full_path)
        return True
    
    async def file_exists(self, file_path: str) -> bool:
        """Check if a file exists in the local filesystem."""
        full_path = self._get_full_path(file_path)
        return os.path.exists(full_path) and os.path.isfile(full_path)
    
    async def list_files(self, directory_path: str) -> List[str]:
        """List files in a directory in the local filesystem."""
        full_path = self._get_full_path(directory_path)
        
        if not os.path.exists(full_path) or not os.path.isdir(full_path):
            return []
        
        # Get relative paths to base_path
        results = []
        for root, _, files in os.walk(full_path):
            for file in files:
                file_path = os.path.join(root, file)
                rel_path = os.path.relpath(file_path, self.base_path)
                results.append(rel_path.replace('\\', '/'))  # Normalize path separators
        
        return results
    
    def get_url(self, file_path: str, expires_in: int = 3600) -> str:
        """
        For local storage, we just return the path relative to the server.
        In a real application, this would depend on how files are served.
        """
        # This would need to be modified based on how your application serves files
        settings = get_settings()
        return f"{settings.SERVER_HOST}/files/{file_path}"


# Import optionally available storage services
try:
    import boto3
    from botocore.exceptions import ClientError
    S3_AVAILABLE = True
except ImportError:
    S3_AVAILABLE = False

try:
    from azure.storage.blob import BlobServiceClient, generate_blob_sas, BlobSasPermissions
    AZURE_BLOB_AVAILABLE = True
except ImportError:
    AZURE_BLOB_AVAILABLE = False


if S3_AVAILABLE:
    class S3StorageService(StorageService):
        """Storage service that uses Amazon S3."""
        
        def __init__(
            self, 
            bucket_name: str,
            aws_access_key_id: Optional[str] = None,
            aws_secret_access_key: Optional[str] = None,
            region_name: Optional[str] = None,
            endpoint_url: Optional[str] = None,
            prefix: str = ""
        ):
            """
            Initialize S3 storage service.
            
            If AWS credentials are not provided, they will be loaded from
            the environment or AWS credential file.
            """
            self.bucket_name = bucket_name
            self.prefix = prefix.rstrip("/") + "/" if prefix else ""
            
            # Initialize S3 client
            self.s3 = boto3.client(
                's3',
                aws_access_key_id=aws_access_key_id,
                aws_secret_access_key=aws_secret_access_key,
                region_name=region_name,
                endpoint_url=endpoint_url
            )
            
            # Check if bucket exists, create if it doesn't
            try:
                self.s3.head_bucket(Bucket=bucket_name)
            except ClientError as e:
                error_code = e.response['Error']['Code']
                if error_code == '404':
                    # Bucket doesn't exist, create it
                    self.s3.create_bucket(Bucket=bucket_name)
                else:
                    # Other error
                    raise
        
        def _get_full_path(self, file_path: str) -> str:
            """Add prefix to path if configured."""
            return f"{self.prefix}{file_path}"
        
        async def store_file(
            self, 
            file_data: FileData, 
            destination_path: str, 
            content_type: Optional[str] = None
        ) -> str:
            """Store a file in S3."""
            full_path = self._get_full_path(destination_path)
            
            # Prepare extra args with content type if provided
            extra_args = {}
            if content_type:
                extra_args['ContentType'] = content_type
            
            # Handle different types of file data
            if isinstance(file_data, bytes):
                self.s3.put_object(
                    Bucket=self.bucket_name,
                    Key=full_path,
                    Body=file_data,
                    **extra_args
                )
            elif isinstance(file_data, UploadFile):
                self.s3.upload_fileobj(
                    file_data.file,
                    self.bucket_name,
                    full_path,
                    ExtraArgs=extra_args
                )
            else:
                self.s3.upload_fileobj(
                    file_data,
                    self.bucket_name,
                    full_path,
                    ExtraArgs=extra_args
                )
            
            return destination_path
        
        async def get_file(self, file_path: str) -> bytes:
            """Retrieve a file from S3."""
            full_path = self._get_full_path(file_path)
            
            try:
                response = self.s3.get_object(
                    Bucket=self.bucket_name,
                    Key=full_path
                )
                return response['Body'].read()
            except ClientError as e:
                if e.response['Error']['Code'] == 'NoSuchKey':
                    raise FileNotFoundError(f"File not found in S3: {file_path}")
                raise
        
        async def delete_file(self, file_path: str) -> bool:
            """Delete a file from S3."""
            full_path = self._get_full_path(file_path)
            
            try:
                self.s3.delete_object(
                    Bucket=self.bucket_name,
                    Key=full_path
                )
                return True
            except ClientError:
                # If we get here, it's likely the file didn't exist
                return False
        
        async def file_exists(self, file_path: str) -> bool:
            """Check if a file exists in S3."""
            full_path = self._get_full_path(file_path)
            
            try:
                self.s3.head_object(
                    Bucket=self.bucket_name,
                    Key=full_path
                )
                return True
            except ClientError as e:
                if e.response['Error']['Code'] == '404':
                    return False
                raise
        
        async def list_files(self, directory_path: str) -> List[str]:
            """List files in a directory in S3."""
            prefix = self._get_full_path(directory_path)
            if not prefix.endswith('/'):
                prefix += '/'
            
            response = self.s3.list_objects_v2(
                Bucket=self.bucket_name,
                Prefix=prefix
            )
            
            if 'Contents' not in response:
                return []
            
            # Remove prefix from returned keys and normalize
            prefix_len = len(self.prefix) if self.prefix else 0
            return [item['Key'][prefix_len:] for item in response['Contents']]
        
        def get_url(self, file_path: str, expires_in: int = 3600) -> str:
            """Generate a presigned URL for accessing the file."""
            full_path = self._get_full_path(file_path)
            
            try:
                url = self.s3.generate_presigned_url(
                    'get_object',
                    Params={
                        'Bucket': self.bucket_name,
                        'Key': full_path
                    },
                    ExpiresIn=expires_in
                )
                return url
            except ClientError:
                raise ValueError(f"Could not generate URL for {file_path}")


if AZURE_BLOB_AVAILABLE:
    class AzureBlobStorageService(StorageService):
        """Storage service that uses Azure Blob Storage."""
        
        def __init__(
            self,
            connection_string: str,
            container_name: str,
            prefix: str = ""
        ):
            """
            Initialize Azure Blob storage service.
            """
            self.connection_string = connection_string
            self.container_name = container_name
            self.prefix = prefix.rstrip("/") + "/" if prefix else ""
            
            # Initialize Azure Blob client
            self.blob_service_client = BlobServiceClient.from_connection_string(connection_string)
            
            # Check if container exists, create if it doesn't
            container_client = self.blob_service_client.get_container_client(container_name)
            if not container_client.exists():
                container_client.create_container()
        
        def _get_full_path(self, file_path: str) -> str:
            """Add prefix to path if configured."""
            return f"{self.prefix}{file_path}"
        
        async def store_file(
            self, 
            file_data: FileData, 
            destination_path: str, 
            content_type: Optional[str] = None
        ) -> str:
            """Store a file in Azure Blob Storage."""
            full_path = self._get_full_path(destination_path)
            
            # Get blob client
            blob_client = self.blob_service_client.get_blob_client(
                container=self.container_name,
                blob=full_path
            )
            
            # Handle different types of file data
            if isinstance(file_data, bytes):
                blob_client.upload_blob(
                    file_data,
                    overwrite=True,
                    content_settings=None if not content_type else {"content_type": content_type}
                )
            elif isinstance(file_data, UploadFile):
                data = await file_data.read()
                blob_client.upload_blob(
                    data,
                    overwrite=True,
                    content_settings=None if not content_type else {"content_type": content_type}
                )
                await file_data.seek(0)  # Reset file position
            else:
                blob_client.upload_blob(
                    file_data,
                    overwrite=True,
                    content_settings=None if not content_type else {"content_type": content_type}
                )
            
            return destination_path
        
        async def get_file(self, file_path: str) -> bytes:
            """Retrieve a file from Azure Blob Storage."""
            full_path = self._get_full_path(file_path)
            
            blob_client = self.blob_service_client.get_blob_client(
                container=self.container_name,
                blob=full_path
            )
            
            try:
                blob_data = blob_client.download_blob()
                return await blob_data.content_as_bytes()
            except Exception as e:
                if "BlobNotFound" in str(e):
                    raise FileNotFoundError(f"File not found in Azure storage: {file_path}")
                raise
        
        async def delete_file(self, file_path: str) -> bool:
            """Delete a file from Azure Blob Storage."""
            full_path = self._get_full_path(file_path)
            
            blob_client = self.blob_service_client.get_blob_client(
                container=self.container_name,
                blob=full_path
            )
            
            try:
                blob_client.delete_blob()
                return True
            except Exception as e:
                if "BlobNotFound" in str(e):
                    return False
                raise
        
        async def file_exists(self, file_path: str) -> bool:
            """Check if a file exists in Azure Blob Storage."""
            full_path = self._get_full_path(file_path)
            
            blob_client = self.blob_service_client.get_blob_client(
                container=self.container_name,
                blob=full_path
            )
            
            return blob_client.exists()
        
        async def list_files(self, directory_path: str) -> List[str]:
            """List files in a directory in Azure Blob Storage."""
            prefix = self._get_full_path(directory_path)
            if not prefix.endswith('/'):
                prefix += '/'
            
            container_client = self.blob_service_client.get_container_client(self.container_name)
            blobs = container_client.list_blobs(name_starts_with=prefix)
            
            # Remove prefix from returned blob names
            prefix_len = len(self.prefix) if self.prefix else 0
            return [blob.name[prefix_len:] for blob in blobs]
        
        def get_url(self, file_path: str, expires_in: int = 3600) -> str:
            """Generate a SAS token URL for accessing the file."""
            full_path = self._get_full_path(file_path)
            
            blob_client = self.blob_service_client.get_blob_client(
                container=self.container_name,
                blob=full_path
            )
            
            # Create a SAS token
            sas_token = generate_blob_sas(
                account_name=blob_client.account_name,
                container_name=self.container_name,
                blob_name=full_path,
                account_key=self.blob_service_client.credential.account_key,
                permission=BlobSasPermissions(read=True),
                expiry=datetime.utcnow() + timedelta(seconds=expires_in)
            )
            
            # Construct the full URL
            return f"{blob_client.url}?{sas_token}"


def get_storage_service() -> StorageService:
    """
    Factory function to get the appropriate storage service based on config.
    """
    settings = get_settings()
    storage_type = settings.STORAGE_TYPE.lower()
    
    if storage_type == "s3" and S3_AVAILABLE:
        return S3StorageService(
            bucket_name=settings.S3_BUCKET_NAME,
            aws_access_key_id=settings.AWS_ACCESS_KEY_ID,
            aws_secret_access_key=settings.AWS_SECRET_ACCESS_KEY,
            region_name=settings.AWS_REGION,
            endpoint_url=settings.S3_ENDPOINT_URL,
            prefix=settings.S3_PREFIX
        )
    elif storage_type == "azure" and AZURE_BLOB_AVAILABLE:
        return AzureBlobStorageService(
            connection_string=settings.AZURE_STORAGE_CONNECTION_STRING,
            container_name=settings.AZURE_CONTAINER_NAME,
            prefix=settings.AZURE_BLOB_PREFIX
        )
    else:
        # Default to local storage
        return LocalStorageService(
            base_path=settings.LOCAL_STORAGE_PATH
        )
