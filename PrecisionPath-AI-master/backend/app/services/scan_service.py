"""
Scan Service Module

This module provides services for working with medical scan files,
leveraging the storage service abstraction for file operations.
"""

import os
import uuid
from datetime import datetime
from typing import BinaryIO, List, Optional, Tuple, Dict, Any, Union

from fastapi import UploadFile

from app.core.storage import get_storage_service, FileData
from app.models.scan import ScanType, ScanStatus


class ScanService:
    """Service for storing and retrieving medical scan files."""
    
    def __init__(self):
        self.storage = get_storage_service()
    
    async def store_scan_file(
        self,
        file_data: FileData,
        user_id: int,
        filename: str,
        scan_type: ScanType,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> Tuple[str, str]:
        """
        Store a scan file in the storage service and return the path.
        
        Args:
            file_data: The file data to store
            user_id: The ID of the user who owns the scan
            filename: Original filename
            scan_type: Type of scan (CT, MRI, etc.)
            metadata: Optional metadata about the scan
            
        Returns:
            Tuple[str, str]: The storage path and unique ID of the stored scan
        """
        # Generate a unique ID for the scan
        scan_id = str(uuid.uuid4())
        
        # Determine file extension
        _, file_ext = os.path.splitext(filename)
        if not file_ext:
            # Default to .dcm for DICOM files
            file_ext = ".dcm"
        
        # Create path based on user ID, date, scan type and unique ID
        today = datetime.now().strftime("%Y-%m-%d")
        storage_path = f"scans/user_{user_id}/{today}/{scan_type.value}/{scan_id}{file_ext}"
        
        # Store the file
        await self.storage.store_file(file_data, storage_path)
        
        return storage_path, scan_id
    
    async def store_scan_series(
        self,
        files: List[Union[UploadFile, BinaryIO, bytes]],
        user_id: int,
        scan_type: ScanType,
        series_id: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> Tuple[List[str], str]:
        """
        Store a series of scan files and return paths.
        
        Args:
            files: List of files to store
            user_id: The ID of the user who owns the scan
            scan_type: Type of scan (CT, MRI, etc.)
            series_id: Optional series ID. If not provided, a new one is generated.
            metadata: Optional metadata about the scan series
            
        Returns:
            Tuple[List[str], str]: List of storage paths and the series ID
        """
        # Generate a series ID if not provided
        if not series_id:
            series_id = str(uuid.uuid4())
        
        # Create paths and store files
        today = datetime.now().strftime("%Y-%m-%d")
        base_path = f"scans/user_{user_id}/{today}/{scan_type.value}/{series_id}"
        
        storage_paths = []
        for i, file_data in enumerate(files):
            if isinstance(file_data, UploadFile):
                filename = file_data.filename
                _, file_ext = os.path.splitext(filename)
                if not file_ext:
                    file_ext = ".dcm"
            else:
                # Default extension for binary data or bytes
                file_ext = ".dcm"
            
            # Ensure unique filenames in the series
            file_path = f"{base_path}/slice_{i:04d}{file_ext}"
            await self.storage.store_file(file_data, file_path)
            storage_paths.append(file_path)
        
        return storage_paths, series_id
    
    async def get_scan_file(self, file_path: str) -> bytes:
        """
        Retrieve a scan file from storage.
        
        Args:
            file_path: The storage path of the file
            
        Returns:
            bytes: The file contents
        """
        return await self.storage.get_file(file_path)
    
    async def get_scan_series(self, series_path: str) -> List[bytes]:
        """
        Retrieve all files in a scan series.
        
        Args:
            series_path: The base path of the series
            
        Returns:
            List[bytes]: The contents of all files in the series
        """
        file_paths = await self.storage.list_files(series_path)
        
        # Sort files to ensure correct order
        file_paths.sort()
        
        # Load all files
        files = []
        for file_path in file_paths:
            file_data = await self.storage.get_file(file_path)
            files.append(file_data)
        
        return files
    
    async def delete_scan(self, file_path: str) -> bool:
        """
        Delete a scan file or series.
        
        Args:
            file_path: The storage path of the file or series
            
        Returns:
            bool: True if deleted successfully, False otherwise
        """
        # Check if this is a directory (series)
        files = await self.storage.list_files(file_path)
        
        if files:
            # This is a series, delete all files
            success = True
            for file_in_series in files:
                if not await self.storage.delete_file(file_in_series):
                    success = False
            return success
        else:
            # This is a single file
            return await self.storage.delete_file(file_path)
    
    def get_scan_url(self, file_path: str, expires_in: int = 3600) -> str:
        """
        Get a URL for accessing a scan file.
        
        Args:
            file_path: The storage path of the file
            expires_in: Number of seconds the URL should be valid
            
        Returns:
            str: URL for accessing the scan file
        """
        return self.storage.get_url(file_path, expires_in)


# Service singleton
scan_service = ScanService()


def get_scan_service() -> ScanService:
    """Get the scan service singleton."""
    return scan_service
