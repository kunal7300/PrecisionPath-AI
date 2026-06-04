#!/usr/bin/env python
"""
Database Backup Script for PrecisionPath AI

This script automates the process of creating database backups according to the configured
retention policy. It can be scheduled via cron or another task scheduler.

Usage:
    python backup_db.py [--type TYPE] [--location LOCATION] [--apply-retention]

Options:
    --type TYPE         Type of backup to create (full or incremental, default: full)
    --location LOCATION Where to store the backup (local, cloud, or both, default: both)
    --apply-retention   Apply retention policy after creating backup
    --dry-run           Show what would be deleted by retention policy without deleting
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
        logging.FileHandler(os.path.join(parent_dir, "logs", "backup.log")),
    ]
)
logger = logging.getLogger("backup-script")

async def main():
    # Parse command line arguments
    parser = argparse.ArgumentParser(description="PrecisionPath AI Database Backup Script")
    parser.add_argument(
        "--type", 
        choices=["full", "incremental"],
        default="full",
        help="Type of backup to create (full or incremental)"
    )
    parser.add_argument(
        "--location",
        choices=["local", "cloud", "both"],
        default="both",
        help="Where to store the backup (local, cloud, or both)"
    )
    parser.add_argument(
        "--apply-retention",
        action="store_true",
        help="Apply retention policy after creating backup"
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Show what would be deleted by retention policy without deleting"
    )
    
    args = parser.parse_args()
    
    # Initialize settings and backup service
    settings = get_settings()
    backup_service = get_backup_service()
    
    # Create the backup
    logger.info(f"Starting {args.type} backup to {args.location}")
    try:
        backup_details = await backup_service.create_backup(
            backup_type=args.type,
            backup_location=args.location
        )
        logger.info(f"Backup created with ID: {backup_details['id']}, filename: {backup_details['filename']}")
    except Exception as e:
        logger.error(f"Backup failed: {str(e)}")
        sys.exit(1)
    
    # Apply retention policy if requested
    if args.apply_retention:
        logger.info("Applying retention policy")
        try:
            retention_result = await backup_service.apply_retention_policy(dry_run=args.dry_run)
            if args.dry_run:
                logger.info(f"Dry run: {len(retention_result['deleted'])} backups would be deleted")
                for backup in retention_result["deleted"]:
                    logger.info(f"  - {backup['filename']} ({backup['timestamp'].isoformat()})")
            else:
                logger.info(f"Deleted {len(retention_result['deleted'])} backups according to retention policy")
            
            logger.info(f"Kept {len(retention_result['kept'])} backups")
        except Exception as e:
            logger.error(f"Failed to apply retention policy: {str(e)}")
    
    logger.info("Backup process completed")

if __name__ == "__main__":
    # Create logs directory if it doesn't exist
    os.makedirs(os.path.join(parent_dir, "logs"), exist_ok=True)
    
    # Run the main function
    asyncio.run(main())
