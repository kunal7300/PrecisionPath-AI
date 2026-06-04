#!/usr/bin/env python
"""
Data Retention Policy Application Script for PrecisionPath AI

This script applies data retention policies to remove expired data according to configured policies.
It can be scheduled via cron or another task scheduler, or run manually as needed.

Usage:
    python apply_retention_policies.py [--category CATEGORY] [--org-id ORG_ID] [--dry-run]

Options:
    --category CATEGORY   Data category to process (scan_images, reports, analysis_results, 
                         user_data, or system_logs). If not specified, all categories are processed.
    --org-id ORG_ID       Organization ID to limit scope. If not specified, applies to all orgs.
    --dry-run             Show what would be deleted without actual deletion
    --help                Show this help message and exit
"""

import os
import sys
import asyncio
import argparse
import logging
from typing import Set, Optional
from datetime import datetime

# Add parent directory to path to import app modules
parent_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.append(parent_dir)

from app.core.retention import (
    get_retention_policy_manager, 
    DataCategory,
    RetentionPolicyManager
)
from app.core.config import get_settings

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler(os.path.join(parent_dir, "logs", "retention.log")),
    ]
)
logger = logging.getLogger("retention-script")

async def main():
    # Parse command line arguments
    parser = argparse.ArgumentParser(description="PrecisionPath AI Data Retention Policy Application Script")
    
    parser.add_argument(
        "--category",
        choices=[cat.value for cat in DataCategory],
        help="Specific data category to process"
    )
    
    parser.add_argument(
        "--org-id",
        help="Organization ID to limit scope"
    )
    
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Show what would be deleted without actual deletion"
    )
    
    args = parser.parse_args()
    
    # Initialize settings and retention policy manager
    settings = get_settings()
    manager = get_retention_policy_manager()
    
    # Load custom policies from database
    await manager.load_custom_policies()
    
    # Process specified categories or all if none specified
    data_categories = None
    if args.category:
        category = DataCategory(args.category)
        data_categories = {category}
        logger.info(f"Processing category: {category.value}")
    else:
        logger.info("Processing all data categories")
    
    # Apply retention policies
    try:
        results = await manager.apply_retention_policies(
            data_categories=data_categories,
            organization_id=args.org_id,
            dry_run=args.dry_run
        )
        
        if args.dry_run:
            logger.info(f"DRY RUN: Would delete {results['deleted_items']} of {results['processed_items']} processed items")
        else:
            logger.info(f"Deleted {results['deleted_items']} of {results['processed_items']} processed items")
        
        # Log detailed results by category
        for category, cat_results in results["by_category"].items():
            logger.info(f"Category {category}: Processed {cat_results['processed']}, Deleted {cat_results['deleted']}, Errors {cat_results['errors']}")
        
        if results["errors"] > 0:
            logger.warning(f"There were {results['errors']} errors during retention policy application")
    
    except Exception as e:
        logger.error(f"Failed to apply retention policies: {str(e)}")
        sys.exit(1)
    
    logger.info("Retention policy application completed")

if __name__ == "__main__":
    # Create logs directory if it doesn't exist
    os.makedirs(os.path.join(parent_dir, "logs"), exist_ok=True)
    
    # Run the main function
    asyncio.run(main())
