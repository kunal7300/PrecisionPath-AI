"""
Database Backup and Disaster Recovery Module for PrecisionPath AI

This module provides utilities for automating database backups, implementing
retention policies, and handling disaster recovery procedures.
"""

import os
import gzip
import shutil
import logging
import tarfile
import tempfile
import subprocess
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Optional, Any, Tuple
import asyncio
import json
import uuid

from fastapi import BackgroundTasks
from .config import get_settings
from .error_handling import BackupException, StorageException
from .storage import get_storage_service, StorageService

# Configure logging
logger = logging.getLogger(__name__)

class BackupService:
    """Service for managing database backups and disaster recovery."""
    
    # Constants for backup types
    BACKUP_TYPE_FULL = "full"  # Full database backup
    BACKUP_TYPE_INCREMENTAL = "incremental"  # Incremental backup (changes since last full backup)
    
    # Backup locations
    BACKUP_LOCATION_LOCAL = "local"  # Local filesystem
    BACKUP_LOCATION_CLOUD = "cloud"  # Cloud storage (through StorageService)
    BACKUP_LOCATION_BOTH = "both"    # Both local and cloud
    
    # Backup status
    BACKUP_STATUS_IN_PROGRESS = "in_progress"
    BACKUP_STATUS_COMPLETED = "completed"
    BACKUP_STATUS_FAILED = "failed"
    
    # Retention policy periods (in days)
    RETENTION_SHORT = 7      # Daily backups for 7 days
    RETENTION_MEDIUM = 30    # Weekly backups for 4 weeks
    RETENTION_LONG = 365     # Monthly backups for 12 months
    
    def __init__(self):
        """Initialize backup service with settings and storage service."""
        self.settings = get_settings()
        self.storage = get_storage_service()
        self.backup_path = self.settings.BACKUP_PATH
        self.db_uri = self.settings.MONGODB_URL
        self.backup_history = []
        
        # Create backup directory if it doesn't exist
        os.makedirs(self.backup_path, exist_ok=True)
    
    async def create_backup(
        self,
        backup_type: str = BACKUP_TYPE_FULL,
        backup_location: str = BACKUP_LOCATION_BOTH,
        collections: Optional[List[str]] = None,
        compression: bool = True,
        background_tasks: Optional[BackgroundTasks] = None
    ) -> Dict[str, Any]:
        """
        Create a database backup with the specified parameters.
        
        Args:
            backup_type: Type of backup (full or incremental)
            backup_location: Where to store the backup (local, cloud, or both)
            collections: Optional list of collections to backup (None for all)
            compression: Whether to compress the backup
            background_tasks: Optional background tasks for async processing
            
        Returns:
            Dict with backup details including ID and status
        """
        backup_id = str(uuid.uuid4())
        timestamp = datetime.utcnow()
        date_str = timestamp.strftime("%Y-%m-%d_%H-%M-%S")
        
        # Build backup filename
        filename_parts = [date_str, backup_type]
        if collections:
            filename_parts.append("partial")
        backup_filename = f"{'-'.join(filename_parts)}-{backup_id}.archive"
        
        if compression:
            backup_filename += ".gz"
        
        # Create backup details record
        backup_details = {
            "id": backup_id,
            "filename": backup_filename,
            "type": backup_type,
            "location": backup_location,
            "timestamp": timestamp,
            "status": self.BACKUP_STATUS_IN_PROGRESS,
            "collections": collections,
            "compressed": compression
        }
        
        # Add record to backup history
        self.backup_history.append(backup_details)
        
        if background_tasks:
            # Schedule backup to run in background
            background_tasks.add_task(
                self._execute_backup,
                backup_details,
                collections
            )
        else:
            # Execute backup synchronously
            await self._execute_backup(backup_details, collections)
        
        return backup_details
    
    async def _execute_backup(
        self,
        backup_details: Dict[str, Any],
        collections: Optional[List[str]] = None
    ) -> None:
        """
        Execute the actual backup operation.
        
        Args:
            backup_details: Details of the backup to execute
            collections: Optional list of collections to backup
        """
        backup_id = backup_details["id"]
        filename = backup_details["filename"]
        compression = backup_details["compressed"]
        backup_location = backup_details["location"]
        
        local_path = os.path.join(self.backup_path, filename)
        
        try:
            # Build mongodump command
            cmd = ["mongodump", "--uri", self.db_uri, "--archive"]
            
            if compression:
                cmd.append("--gzip")
            
            if collections:
                for collection in collections:
                    cmd.extend(["--collection", collection])
            
            # Redirect output to file
            if backup_location in [self.BACKUP_LOCATION_LOCAL, self.BACKUP_LOCATION_BOTH]:
                with open(local_path, 'wb') as output_file:
                    process = await asyncio.create_subprocess_exec(
                        *cmd,
                        stdout=output_file,
                        stderr=subprocess.PIPE
                    )
                    _, stderr = await process.communicate()
                
                if process.returncode != 0:
                    error_message = stderr.decode() if stderr else "Unknown error during backup"
                    raise BackupException(f"Backup failed: {error_message}")
                    
                logger.info(f"Backup successfully created at {local_path}")
            
            # Upload to cloud storage if requested
            if backup_location in [self.BACKUP_LOCATION_CLOUD, self.BACKUP_LOCATION_BOTH]:
                if backup_location == self.BACKUP_LOCATION_CLOUD:
                    # If we don't have a local file yet, create a temporary one
                    with tempfile.NamedTemporaryFile(delete=False) as temp_file:
                        temp_path = temp_file.name
                        
                        process = await asyncio.create_subprocess_exec(
                            *cmd,
                            stdout=temp_file,
                            stderr=subprocess.PIPE
                        )
                        _, stderr = await process.communicate()
                        
                        if process.returncode != 0:
                            error_message = stderr.decode() if stderr else "Unknown error during backup"
                            raise BackupException(f"Backup failed: {error_message}")
                    
                    local_path = temp_path
                
                # Upload to cloud storage
                try:
                    with open(local_path, 'rb') as file:
                        cloud_path = f"backups/{filename}"
                        await self.storage.store_file(
                            file, 
                            cloud_path,
                            content_type="application/gzip" if compression else "application/octet-stream"
                        )
                    logger.info(f"Backup successfully uploaded to cloud storage at {cloud_path}")
                    
                    # Remove temp file if we created one
                    if backup_location == self.BACKUP_LOCATION_CLOUD:
                        os.unlink(local_path)
                        
                except Exception as e:
                    raise StorageException(f"Failed to upload backup to cloud storage: {str(e)}")
            
            # Update backup status
            self._update_backup_status(backup_id, self.BACKUP_STATUS_COMPLETED)
            
        except Exception as e:
            logger.error(f"Backup failed: {str(e)}")
            self._update_backup_status(backup_id, self.BACKUP_STATUS_FAILED, {"error": str(e)})
            raise
    
    async def restore_backup(
        self, 
        backup_id: Optional[str] = None,
        filename: Optional[str] = None,
        from_cloud: bool = False,
        drop: bool = False
    ) -> Dict[str, Any]:
        """
        Restore a database from a backup.
        
        Args:
            backup_id: ID of the backup to restore (retrieves from history)
            filename: Specific filename to restore (alternative to backup_id)
            from_cloud: Whether to retrieve the backup from cloud storage
            drop: Whether to drop the collections before restoring
            
        Returns:
            Dict with restore operation details
        """
        if not backup_id and not filename:
            raise BackupException("Must provide either backup_id or filename for restoration")
        
        # Get backup details if using backup_id
        backup_details = None
        if backup_id:
            for backup in self.backup_history:
                if backup["id"] == backup_id:
                    backup_details = backup
                    filename = backup["filename"]
                    break
            
            if not backup_details:
                raise BackupException(f"No backup found with ID: {backup_id}")
        
        start_time = datetime.utcnow()
        restore_path = None
        
        try:
            if from_cloud:
                # Download from cloud storage to a temp file
                cloud_path = f"backups/{filename}"
                with tempfile.NamedTemporaryFile(delete=False) as temp_file:
                    restore_path = temp_file.name
                
                file_data = await self.storage.get_file(cloud_path)
                
                with open(restore_path, 'wb') as f:
                    f.write(file_data)
                    
                logger.info(f"Downloaded backup from cloud storage at {cloud_path}")
            else:
                # Use local file
                restore_path = os.path.join(self.backup_path, filename)
                if not os.path.exists(restore_path):
                    raise BackupException(f"Backup file not found at {restore_path}")
            
            # Build mongorestore command
            cmd = ["mongorestore", "--uri", self.db_uri, "--archive", restore_path]
            
            if filename.endswith(".gz"):
                cmd.append("--gzip")
                
            if drop:
                cmd.append("--drop")
            
            # Execute restore
            process = await asyncio.create_subprocess_exec(
                *cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE
            )
            
            stdout, stderr = await process.communicate()
            
            if process.returncode != 0:
                error_message = stderr.decode() if stderr else "Unknown error during restore"
                raise BackupException(f"Restore failed: {error_message}")
            
            end_time = datetime.utcnow()
            
            logger.info(f"Restore completed successfully from {restore_path}")
            
            # Clean up temp file if needed
            if from_cloud:
                os.unlink(restore_path)
            
            return {
                "success": True,
                "backup_id": backup_id,
                "filename": filename,
                "start_time": start_time,
                "end_time": end_time,
                "duration_seconds": (end_time - start_time).total_seconds()
            }
            
        except Exception as e:
            logger.error(f"Restore failed: {str(e)}")
            
            # Clean up temp file if needed
            if from_cloud and restore_path and os.path.exists(restore_path):
                os.unlink(restore_path)
                
            raise BackupException(f"Failed to restore from backup: {str(e)}")
    
    async def list_backups(
        self,
        limit: int = 100,
        skip: int = 0,
        backup_type: Optional[str] = None,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
        include_cloud: bool = True,
        include_local: bool = True
    ) -> Dict[str, Any]:
        """
        List available backups matching the specified criteria.
        
        Args:
            limit: Maximum number of backups to return
            skip: Number of backups to skip (pagination)
            backup_type: Filter by backup type
            start_date: Filter by backup date (start)
            end_date: Filter by backup date (end)
            include_cloud: Include backups stored in cloud
            include_local: Include backups stored locally
            
        Returns:
            Dict with list of backups and metadata
        """
        # Combine backups from history record and filesystem/cloud scan
        all_backups = []
        
        # Add backups from history
        for backup in self.backup_history:
            all_backups.append(backup)
        
        # Scan local backup directory for files not in history
        if include_local:
            backup_files = [f for f in os.listdir(self.backup_path) 
                           if os.path.isfile(os.path.join(self.backup_path, f)) and 
                           (f.endswith('.archive') or f.endswith('.archive.gz'))]
            
            for filename in backup_files:
                # Check if backup is already in history
                if not any(b["filename"] == filename for b in self.backup_history):
                    # Parse date from filename
                    try:
                        date_str = filename.split('-')[0]
                        timestamp = datetime.strptime(date_str, "%Y-%m-%d_%H-%M-%S")
                        
                        # Parse backup type from filename
                        parts = filename.split('-')
                        if len(parts) > 1:
                            b_type = parts[1]
                        else:
                            b_type = self.BACKUP_TYPE_FULL
                            
                        backup_details = {
                            "id": filename.split('-')[-1].split('.')[0],
                            "filename": filename,
                            "type": b_type,
                            "location": self.BACKUP_LOCATION_LOCAL,
                            "timestamp": timestamp,
                            "status": self.BACKUP_STATUS_COMPLETED,
                            "collections": None,
                            "compressed": filename.endswith('.gz'),
                            "discovered": True  # Flag to indicate this was discovered, not tracked
                        }
                        all_backups.append(backup_details)
                    except Exception as e:
                        logger.warning(f"Could not parse backup filename: {filename}, error: {str(e)}")
        
        # Scan cloud storage for backups
        if include_cloud:
            try:
                cloud_backups = await self.storage.list_files("backups/")
                
                for cloud_path in cloud_backups:
                    filename = os.path.basename(cloud_path)
                    
                    # Check if backup is already in our list (might be both in cloud and local)
                    if not any(b["filename"] == filename for b in all_backups):
                        # Parse date from filename
                        try:
                            date_str = filename.split('-')[0]
                            timestamp = datetime.strptime(date_str, "%Y-%m-%d_%H-%M-%S")
                            
                            # Parse backup type from filename
                            parts = filename.split('-')
                            if len(parts) > 1:
                                b_type = parts[1]
                            else:
                                b_type = self.BACKUP_TYPE_FULL
                                
                            backup_details = {
                                "id": filename.split('-')[-1].split('.')[0],
                                "filename": filename,
                                "type": b_type,
                                "location": self.BACKUP_LOCATION_CLOUD,
                                "timestamp": timestamp,
                                "status": self.BACKUP_STATUS_COMPLETED,
                                "collections": None,
                                "compressed": filename.endswith('.gz'),
                                "discovered": True  # Flag to indicate this was discovered, not tracked
                            }
                            all_backups.append(backup_details)
                        except Exception as e:
                            logger.warning(f"Could not parse backup filename: {filename}, error: {str(e)}")
            except Exception as e:
                logger.error(f"Failed to list cloud backups: {str(e)}")
        
        # Apply filters
        filtered_backups = all_backups
        
        if backup_type:
            filtered_backups = [b for b in filtered_backups if b["type"] == backup_type]
            
        if start_date:
            filtered_backups = [b for b in filtered_backups if b["timestamp"] >= start_date]
            
        if end_date:
            filtered_backups = [b for b in filtered_backups if b["timestamp"] <= end_date]
        
        # Sort by timestamp (newest first)
        sorted_backups = sorted(filtered_backups, key=lambda b: b["timestamp"], reverse=True)
        
        # Apply pagination
        paginated_backups = sorted_backups[skip:skip + limit]
        
        return {
            "backups": paginated_backups,
            "total": len(sorted_backups),
            "limit": limit,
            "skip": skip
        }
    
    async def apply_retention_policy(self, dry_run: bool = False) -> Dict[str, Any]:
        """
        Apply retention policies to existing backups.
        
        Args:
            dry_run: If True, only report what would be deleted without actual deletion
            
        Returns:
            Dict with details about deleted backups
        """
        # Get all backups
        all_backups = await self.list_backups(limit=10000)
        backups = all_backups["backups"]
        
        # Sort by timestamp (oldest first for processing)
        backups.sort(key=lambda b: b["timestamp"])
        
        # Group backups by day, week, and month for retention policy
        daily_backups = {}
        weekly_backups = {}
        monthly_backups = {}
        
        for backup in backups:
            timestamp = backup["timestamp"]
            
            # Daily key: YYYY-MM-DD
            day_key = timestamp.strftime("%Y-%m-%d")
            if day_key not in daily_backups:
                daily_backups[day_key] = []
            daily_backups[day_key].append(backup)
            
            # Weekly key: YYYY-WW (year-week number)
            week_key = f"{timestamp.year}-{timestamp.strftime('%U')}"
            if week_key not in weekly_backups:
                weekly_backups[week_key] = []
            weekly_backups[week_key].append(backup)
            
            # Monthly key: YYYY-MM
            month_key = timestamp.strftime("%Y-%m")
            if month_key not in monthly_backups:
                monthly_backups[month_key] = []
            monthly_backups[month_key].append(backup)
        
        now = datetime.utcnow()
        backups_to_delete = []
        backups_to_keep = []
        
        # Process daily backups (keep all from the last RETENTION_SHORT days)
        cutoff_daily = now - timedelta(days=self.RETENTION_SHORT)
        
        for day_key, day_backups in daily_backups.items():
            # Parse day key back to date for comparison
            day_date = datetime.strptime(day_key, "%Y-%m-%d")
            
            if day_date < cutoff_daily:
                # This day is older than our retention period
                # Keep the last backup of the day, delete the rest
                if day_backups:
                    # Sort by timestamp (newest first)
                    day_backups.sort(key=lambda b: b["timestamp"], reverse=True)
                    # Keep the newest backup
                    backups_to_keep.append(day_backups[0])
                    # Delete the rest
                    backups_to_delete.extend(day_backups[1:])
            else:
                # This day is within retention period, keep all backups
                backups_to_keep.extend(day_backups)
        
        # Process weekly backups (keep one per week for RETENTION_MEDIUM days)
        cutoff_weekly = now - timedelta(days=self.RETENTION_MEDIUM)
        
        for week_key, week_backups in weekly_backups.items():
            # Parse year and week number
            year, week_num = week_key.split('-')
            # Create a date for the beginning of this week
            week_date = datetime.strptime(f"{year}-{week_num}-1", "%Y-%U-%w")
            
            if week_date < cutoff_weekly and week_date >= cutoff_daily:
                # This week is between daily and weekly cutoffs
                # Check if we already decided to keep a backup from this week
                week_to_keep = False
                for backup in backups_to_keep:
                    backup_week_key = f"{backup['timestamp'].year}-{backup['timestamp'].strftime('%U')}"
                    if backup_week_key == week_key:
                        week_to_keep = True
                        break
                
                if not week_to_keep and week_backups:
                    # Keep the newest backup from this week
                    week_backups.sort(key=lambda b: b["timestamp"], reverse=True)
                    backups_to_keep.append(week_backups[0])
        
        # Process monthly backups (keep one per month for RETENTION_LONG days)
        cutoff_monthly = now - timedelta(days=self.RETENTION_LONG)
        
        for month_key, month_backups in monthly_backups.items():
            # Parse year and month
            year, month = month_key.split('-')
            # Create a date for the first day of this month
            month_date = datetime(int(year), int(month), 1)
            
            if month_date < cutoff_monthly and month_date >= cutoff_weekly:
                # This month is between weekly and monthly cutoffs
                # Check if we already decided to keep a backup from this month
                month_to_keep = False
                for backup in backups_to_keep:
                    backup_month_key = backup['timestamp'].strftime("%Y-%m")
                    if backup_month_key == month_key:
                        month_to_keep = True
                        break
                
                if not month_to_keep and month_backups:
                    # Keep the newest backup from this month
                    month_backups.sort(key=lambda b: b["timestamp"], reverse=True)
                    backups_to_keep.append(month_backups[0])
        
        # Calculate final list of backups to delete (exclude any in backups_to_keep)
        final_delete_list = []
        for backup in backups:
            # Check if this backup should be kept
            is_kept = False
            for keep_backup in backups_to_keep:
                if backup["id"] == keep_backup["id"]:
                    is_kept = True
                    break
            
            # If not kept and older than short retention, add to delete list
            if not is_kept and backup["timestamp"] < cutoff_daily:
                final_delete_list.append(backup)
        
        # Delete backups if not a dry run
        if not dry_run:
            deleted = await self._delete_backups(final_delete_list)
        else:
            deleted = final_delete_list
        
        return {
            "deleted": deleted,
            "kept": backups_to_keep,
            "dry_run": dry_run,
            "retention_policies": {
                "daily_days": self.RETENTION_SHORT,
                "weekly_days": self.RETENTION_MEDIUM,
                "monthly_days": self.RETENTION_LONG
            }
        }
    
    async def _delete_backups(self, backups: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Delete the specified backups.
        
        Args:
            backups: List of backup details to delete
            
        Returns:
            List of successfully deleted backups
        """
        deleted = []
        
        for backup in backups:
            try:
                filename = backup["filename"]
                location = backup.get("location", self.BACKUP_LOCATION_BOTH)
                
                if location in [self.BACKUP_LOCATION_LOCAL, self.BACKUP_LOCATION_BOTH]:
                    local_path = os.path.join(self.backup_path, filename)
                    if os.path.exists(local_path):
                        os.remove(local_path)
                        logger.info(f"Deleted local backup: {local_path}")
                
                if location in [self.BACKUP_LOCATION_CLOUD, self.BACKUP_LOCATION_BOTH]:
                    cloud_path = f"backups/{filename}"
                    try:
                        await self.storage.delete_file(cloud_path)
                        logger.info(f"Deleted cloud backup: {cloud_path}")
                    except Exception as e:
                        logger.warning(f"Failed to delete cloud backup {cloud_path}: {str(e)}")
                
                # Remove from backup history if present
                for i, history_backup in enumerate(self.backup_history):
                    if history_backup["id"] == backup["id"]:
                        self.backup_history.pop(i)
                        break
                
                deleted.append(backup)
                
            except Exception as e:
                logger.error(f"Failed to delete backup {backup['id']}: {str(e)}")
        
        return deleted
    
    def _update_backup_status(
        self,
        backup_id: str,
        status: str,
        additional_info: Optional[Dict[str, Any]] = None
    ) -> None:
        """
        Update the status of a backup in the history.
        
        Args:
            backup_id: ID of the backup to update
            status: New status value
            additional_info: Optional additional information to add
        """
        for i, backup in enumerate(self.backup_history):
            if backup["id"] == backup_id:
                self.backup_history[i]["status"] = status
                
                if additional_info:
                    for key, value in additional_info.items():
                        self.backup_history[i][key] = value
                
                if status == self.BACKUP_STATUS_COMPLETED:
                    self.backup_history[i]["completed_at"] = datetime.utcnow()
                
                break


# Instantiate the backup service
_backup_service = None

def get_backup_service() -> BackupService:
    """
    Get the backup service singleton instance.
    
    Returns:
        BackupService: The backup service instance
    """
    global _backup_service
    if _backup_service is None:
        _backup_service = BackupService()
    return _backup_service
