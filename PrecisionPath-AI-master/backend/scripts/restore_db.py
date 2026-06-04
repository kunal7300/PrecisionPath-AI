#!/usr/bin/env python
"""
Database Restore Script for PrecisionPath AI

This script facilitates restoring the database from a backup. It provides options
to select a backup by ID, filename, or select the most recent backup.

Usage:
    python restore_db.py [--backup-id ID | --filename FILENAME | --most-recent]
                         [--from-cloud] [--drop] [--list]

Options:
    --backup-id ID      ID of the backup to restore
    --filename FILENAME Name of the backup file to restore
    --most-recent       Use the most recent backup
    --from-cloud        Retrieve the backup from cloud storage
    --drop              Drop collections before restoring
    --list              List available backups and exit
    --help              Show this help message and exit

Environment variables:
    MONGODB_URL         MongoDB connection string
    BACKUP_PATH         Local path for backup storage
"""

import os
import sys
import asyncio
import argparse
import logging
from datetime import datetime

# Add parent directory to path to import app modules
parent_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.append(parent_dir)

from app.core.backup import get_backup_service, BackupService
from app.core.config import get_settings

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler(os.path.join(parent_dir, "logs", "restore.log")),
    ]
)
logger = logging.getLogger("restore-script")

async def list_backups(backup_service):
    """List all available backups."""
    backups = await backup_service.list_backups(
        limit=100,
        include_cloud=True,
        include_local=True
    )
    
    if not backups["backups"]:
        logger.info("No backups found")
        return
    
    logger.info(f"Available backups (total: {backups['total']}):")
    for i, backup in enumerate(backups["backups"], 1):
        timestamp = backup["timestamp"].isoformat() if backup["timestamp"] else "N/A"
        logger.info(f"{i}. ID: {backup['id']}, File: {backup['filename']}, Date: {timestamp}, Type: {backup['type']}, Location: {backup['location']}")
    
    return backups["backups"]

async def get_most_recent_backup(backup_service):
    """Get the most recent backup."""
    backups = await backup_service.list_backups(
        limit=1,
        include_cloud=True,
        include_local=True
    )
    
    if not backups["backups"]:
        return None
    
    return backups["backups"][0]

async def main():
    # Parse command line arguments
    parser = argparse.ArgumentParser(description="PrecisionPath AI Database Restore Script")
    
    # Mutually exclusive group for backup selection
    backup_group = parser.add_mutually_exclusive_group()
    backup_group.add_argument(
        "--backup-id",
        help="ID of the backup to restore"
    )
    backup_group.add_argument(
        "--filename",
        help="Name of the backup file to restore"
    )
    backup_group.add_argument(
        "--most-recent",
        action="store_true",
        help="Use the most recent backup"
    )
    
    # Other options
    parser.add_argument(
        "--from-cloud",
        action="store_true",
        help="Retrieve the backup from cloud storage"
    )
    parser.add_argument(
        "--drop",
        action="store_true",
        help="Drop collections before restoring"
    )
    parser.add_argument(
        "--list",
        action="store_true",
        help="List available backups and exit"
    )
    
    args = parser.parse_args()
    
    # Initialize settings and backup service
    settings = get_settings()
    backup_service = get_backup_service()
    
    # Create logs directory if it doesn't exist
    os.makedirs(os.path.join(parent_dir, "logs"), exist_ok=True)
    
    # List backups if requested
    if args.list:
        await list_backups(backup_service)
        return
    
    # Determine which backup to restore
    backup_id = args.backup_id
    filename = args.filename
    
    if args.most_recent:
        most_recent_backup = await get_most_recent_backup(backup_service)
        if not most_recent_backup:
            logger.error("No backups found")
            sys.exit(1)
        
        backup_id = most_recent_backup["id"]
        filename = most_recent_backup["filename"]
        logger.info(f"Using most recent backup: ID: {backup_id}, File: {filename}, Date: {most_recent_backup['timestamp'].isoformat()}")
    
    if not backup_id and not filename:
        logger.error("Must specify a backup ID, filename, or use --most-recent")
        parser.print_help()
        sys.exit(1)
    
    # Prompt for confirmation
    confirm = input(f"Are you sure you want to restore the database from backup? This will overwrite current data. (y/N): ")
    if confirm.lower() != 'y':
        logger.info("Restore cancelled by user")
        return
    
    # Perform the restoration
    logger.info(f"Starting database restoration from {'cloud' if args.from_cloud else 'local'} backup")
    try:
        result = await backup_service.restore_backup(
            backup_id=backup_id,
            filename=filename,
            from_cloud=args.from_cloud,
            drop=args.drop
        )
        
        logger.info(f"Restore completed successfully in {result['duration_seconds']:.2f} seconds")
    except Exception as e:
        logger.error(f"Restore failed: {str(e)}")
        sys.exit(1)
    
    logger.info("Database restoration complete")

if __name__ == "__main__":
    asyncio.run(main())
