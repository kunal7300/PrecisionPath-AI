"""
Data Retention Policy Implementation Module for PrecisionPath AI

This module provides utilities for implementing and enforcing data retention
policies according to user preferences and regulatory requirements.
"""

from datetime import datetime, timedelta
from enum import Enum
from typing import Dict, List, Optional, Any, Union, Set
import logging
import asyncio

from app.core.config import get_settings
from app.core.error_handling import BadRequestException
from app.core.database import db

# Configure logging
logger = logging.getLogger(__name__)

class RetentionPeriod(Enum):
    """Enumeration of standard retention periods."""
    INDEFINITE = "indefinite"  # Data kept indefinitely until explicitly deleted
    ONE_YEAR = "one_year"      # Data kept for one year
    THREE_YEARS = "three_years"  # Data kept for three years
    FIVE_YEARS = "five_years"  # Data kept for five years
    SEVEN_YEARS = "seven_years"  # Data kept for seven years (standard medical record retention)
    TEN_YEARS = "ten_years"    # Data kept for ten years
    CUSTOM = "custom"          # Custom retention period


class DataCategory(Enum):
    """Enumeration of data categories for retention policies."""
    SCAN_IMAGES = "scan_images"  # Medical scan images (CT, MRI, etc.)
    REPORTS = "reports"          # Medical reports
    ANALYSIS_RESULTS = "analysis_results"  # Results of AI analysis
    USER_DATA = "user_data"      # User profile and account data
    SYSTEM_LOGS = "system_logs"  # System logs and audit trails


class RetentionPolicy:
    """
    Represents a retention policy for a specific data category.
    """
    
    def __init__(
        self,
        category: DataCategory,
        period: RetentionPeriod,
        days: Optional[int] = None,
        description: str = "",
        regulatory_basis: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None
    ):
        """
        Initialize a retention policy.
        
        Args:
            category: The data category this policy applies to
            period: The retention period (from RetentionPeriod enum)
            days: For custom periods, the number of days to retain data
            description: Human-readable description of the policy
            regulatory_basis: Optional reference to regulations requiring this policy
            metadata: Additional metadata for the policy
        """
        self.category = category
        self.period = period
        self.description = description
        self.regulatory_basis = regulatory_basis
        self.metadata = metadata or {}
        
        # Validate and set days
        if period == RetentionPeriod.CUSTOM:
            if days is None or days <= 0:
                raise ValueError("Custom retention period requires a positive number of days")
            self.days = days
        else:
            self.days = self._get_days_from_period(period)
    
    def _get_days_from_period(self, period: RetentionPeriod) -> Optional[int]:
        """Convert a retention period enum to days."""
        if period == RetentionPeriod.INDEFINITE:
            return None  # Indefinite means no automatic deletion
        
        period_mapping = {
            RetentionPeriod.ONE_YEAR: 365,
            RetentionPeriod.THREE_YEARS: 365 * 3,
            RetentionPeriod.FIVE_YEARS: 365 * 5,
            RetentionPeriod.SEVEN_YEARS: 365 * 7,
            RetentionPeriod.TEN_YEARS: 365 * 10
        }
        
        return period_mapping.get(period)
    
    def get_expiry_date(self, creation_date: datetime) -> Optional[datetime]:
        """
        Calculate when data should expire based on creation date.
        
        Args:
            creation_date: The date the data was created
            
        Returns:
            Optional[datetime]: The expiry date, or None if the retention is indefinite
        """
        if self.period == RetentionPeriod.INDEFINITE or self.days is None:
            return None
        
        return creation_date + timedelta(days=self.days)
    
    def is_expired(self, creation_date: datetime) -> bool:
        """
        Check if data created on the given date is expired according to this policy.
        
        Args:
            creation_date: The date the data was created
            
        Returns:
            bool: True if the data should be expired, False otherwise
        """
        if self.period == RetentionPeriod.INDEFINITE or self.days is None:
            return False
        
        expiry_date = self.get_expiry_date(creation_date)
        return expiry_date is not None and datetime.utcnow() >= expiry_date
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert the retention policy to a dictionary."""
        return {
            "category": self.category.value,
            "period": self.period.value,
            "days": self.days,
            "description": self.description,
            "regulatory_basis": self.regulatory_basis,
            "metadata": self.metadata
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "RetentionPolicy":
        """Create a RetentionPolicy from a dictionary."""
        return cls(
            category=DataCategory(data["category"]),
            period=RetentionPeriod(data["period"]),
            days=data.get("days"),
            description=data.get("description", ""),
            regulatory_basis=data.get("regulatory_basis"),
            metadata=data.get("metadata", {})
        )


class RetentionPolicyManager:
    """
    Manager class for handling data retention policies and enforcement.
    """
    
    def __init__(self):
        """Initialize the retention policy manager."""
        self.settings = get_settings()
        self.policies = self._load_default_policies()
        self.custom_policies = {}  # Custom policies by organization ID
    
    def _load_default_policies(self) -> Dict[DataCategory, RetentionPolicy]:
        """Load the default retention policies."""
        return {
            DataCategory.SCAN_IMAGES: RetentionPolicy(
                category=DataCategory.SCAN_IMAGES,
                period=RetentionPeriod.SEVEN_YEARS,
                description="Medical scan images are retained for 7 years in compliance with medical record requirements",
                regulatory_basis="HIPAA, State Medical Record Laws"
            ),
            DataCategory.REPORTS: RetentionPolicy(
                category=DataCategory.REPORTS,
                period=RetentionPeriod.SEVEN_YEARS,
                description="Medical reports are retained for 7 years in compliance with medical record requirements",
                regulatory_basis="HIPAA, State Medical Record Laws"
            ),
            DataCategory.ANALYSIS_RESULTS: RetentionPolicy(
                category=DataCategory.ANALYSIS_RESULTS,
                period=RetentionPeriod.SEVEN_YEARS,
                description="Analysis results are retained for 7 years in compliance with medical record requirements",
                regulatory_basis="HIPAA, State Medical Record Laws"
            ),
            DataCategory.USER_DATA: RetentionPolicy(
                category=DataCategory.USER_DATA,
                period=RetentionPeriod.FIVE_YEARS,
                description="User data is retained for 5 years after account inactivity",
                regulatory_basis="Internal Policy, GDPR, CCPA"
            ),
            DataCategory.SYSTEM_LOGS: RetentionPolicy(
                category=DataCategory.SYSTEM_LOGS,
                period=RetentionPeriod.THREE_YEARS,
                description="System logs are retained for 3 years to support audit requirements",
                regulatory_basis="HIPAA, SOC 2"
            )
        }
    
    async def get_policy(
        self, 
        category: DataCategory,
        organization_id: Optional[str] = None
    ) -> RetentionPolicy:
        """
        Get the retention policy for a specific data category.
        
        Args:
            category: The data category
            organization_id: Optional organization ID for custom policies
            
        Returns:
            RetentionPolicy: The applicable retention policy
        """
        # Check for organization-specific policies if an org ID is provided
        if organization_id and organization_id in self.custom_policies:
            org_policies = self.custom_policies[organization_id]
            if category in org_policies:
                return org_policies[category]
        
        # Fallback to default policies
        if category in self.policies:
            return self.policies[category]
        
        # If no policy exists, use a default safe policy
        return RetentionPolicy(
            category=category,
            period=RetentionPeriod.FIVE_YEARS,
            description="Default retention policy (5 years)",
            regulatory_basis="Internal Policy"
        )
    
    async def set_custom_policy(
        self,
        organization_id: str,
        category: DataCategory,
        period: RetentionPeriod,
        days: Optional[int] = None,
        description: Optional[str] = None,
        regulatory_basis: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None
    ) -> RetentionPolicy:
        """
        Set a custom retention policy for an organization.
        
        Args:
            organization_id: The organization ID
            category: The data category
            period: The retention period
            days: For custom periods, the number of days
            description: Optional description of the policy
            regulatory_basis: Optional regulatory basis
            metadata: Optional additional metadata
            
        Returns:
            RetentionPolicy: The created or updated policy
        """
        # Create the policy
        policy = RetentionPolicy(
            category=category,
            period=period,
            days=days,
            description=description or f"Custom retention policy for {category.value}",
            regulatory_basis=regulatory_basis,
            metadata=metadata
        )
        
        # Initialize organization dictionary if needed
        if organization_id not in self.custom_policies:
            self.custom_policies[organization_id] = {}
        
        # Set the policy
        self.custom_policies[organization_id][category] = policy
        
        # Save to database
        await self._save_custom_policy(organization_id, policy)
        
        return policy
    
    async def _save_custom_policy(self, organization_id: str, policy: RetentionPolicy) -> None:
        """
        Save a custom policy to the database.
        
        Args:
            organization_id: The organization ID
            policy: The retention policy to save
        """
        # Save to the retention_policies collection
        await db.db["retention_policies"].update_one(
            {
                "organization_id": organization_id,
                "category": policy.category.value
            },
            {
                "$set": {
                    "organization_id": organization_id,
                    **policy.to_dict(),
                    "updated_at": datetime.utcnow()
                }
            },
            upsert=True
        )
    
    async def load_custom_policies(self) -> None:
        """Load all custom policies from the database."""
        cursor = db.db["retention_policies"].find({})
        policies = {}
        
        async for policy_doc in cursor:
            org_id = policy_doc["organization_id"]
            
            if org_id not in policies:
                policies[org_id] = {}
            
            # Create policy object
            try:
                policy = RetentionPolicy.from_dict(policy_doc)
                policies[org_id][policy.category] = policy
            except (ValueError, KeyError) as e:
                logger.error(f"Error loading policy: {e}")
        
        self.custom_policies = policies
    
    async def apply_retention_policies(
        self, 
        data_categories: Optional[Set[DataCategory]] = None,
        organization_id: Optional[str] = None,
        dry_run: bool = False
    ) -> Dict[str, Any]:
        """
        Apply retention policies to data and remove expired data.
        
        Args:
            data_categories: Optional set of specific categories to process
            organization_id: Optional organization ID to limit scope
            dry_run: If True, only report what would be deleted without deletion
            
        Returns:
            Dict with summary of processed data and removed items
        """
        # If no categories specified, process all
        categories_to_process = data_categories or set(DataCategory)
        
        results = {
            "processed_items": 0,
            "deleted_items": 0,
            "errors": 0,
            "dry_run": dry_run,
            "by_category": {}
        }
        
        # Process each category
        for category in categories_to_process:
            category_result = await self._apply_policy_to_category(
                category, 
                organization_id=organization_id, 
                dry_run=dry_run
            )
            
            results["by_category"][category.value] = category_result
            results["processed_items"] += category_result["processed"]
            results["deleted_items"] += category_result["deleted"]
            results["errors"] += category_result["errors"]
        
        return results
    
    async def _apply_policy_to_category(
        self,
        category: DataCategory,
        organization_id: Optional[str] = None,
        dry_run: bool = False
    ) -> Dict[str, Any]:
        """
        Apply retention policy to a specific data category.
        
        Args:
            category: The data category to process
            organization_id: Optional organization ID to limit scope
            dry_run: If True, only report without deletion
            
        Returns:
            Dict with processing results for the category
        """
        result = {
            "category": category.value,
            "processed": 0,
            "deleted": 0,
            "errors": 0
        }
        
        # Get the appropriate collection and query based on category
        collection, query, date_field = self._get_collection_info(category, organization_id)
        
        if not collection:
            logger.warning(f"No collection defined for category {category.value}")
            return result
        
        # Get retention policy (may be org-specific)
        policy = await self.get_policy(category, organization_id)
        
        # Skip indefinite retention
        if policy.period == RetentionPeriod.INDEFINITE:
            logger.info(f"Skipping {category.value} - retention policy is indefinite")
            return result
        
        # Calculate cutoff date
        cutoff_date = datetime.utcnow() - timedelta(days=policy.days)
        
        # Add date condition to query
        date_query = {date_field: {"$lt": cutoff_date}}
        if query:
            query.update(date_query)
        else:
            query = date_query
        
        # Count items to be processed
        count = await db.db[collection].count_documents(query)
        result["processed"] = count
        
        logger.info(f"Found {count} expired {category.value} items")
        
        if count > 0 and not dry_run:
            try:
                # For scan images, we need to delete from storage too
                if category == DataCategory.SCAN_IMAGES:
                    await self._process_expired_scan_images(query, result)
                else:
                    # For other types, just delete from database
                    delete_result = await db.db[collection].delete_many(query)
                    result["deleted"] = delete_result.deleted_count
            except Exception as e:
                logger.error(f"Error applying retention policy to {category.value}: {str(e)}")
                result["errors"] += 1
        
        return result
    
    async def _process_expired_scan_images(
        self,
        query: Dict[str, Any],
        result: Dict[str, Any]
    ) -> None:
        """
        Process expired scan images, deleting from both database and storage.
        
        Args:
            query: Database query to find expired items
            result: Result dictionary to update
        """
        from app.core.storage import get_storage_service
        from app.models.scan import Scan
        
        storage = get_storage_service()
        
        # Get all expired scan records
        cursor = db.db["scans"].find(query)
        deleted = 0
        errors = 0
        
        async for scan_doc in cursor:
            try:
                # Delete storage files for the scan
                scan = Scan.from_dict(scan_doc)
                
                # Delete all files
                if scan.file_paths:
                    for file_path in scan.file_paths:
                        try:
                            await storage.delete_file(file_path)
                        except Exception as e:
                            logger.warning(f"Error deleting file {file_path}: {str(e)}")
                            errors += 1
                
                # Delete database record
                await db.db["scans"].delete_one({"_id": scan.id})
                deleted += 1
                
            except Exception as e:
                logger.error(f"Error processing scan {scan_doc.get('_id', 'unknown')}: {str(e)}")
                errors += 1
        
        result["deleted"] = deleted
        result["errors"] = errors
    
    def _get_collection_info(
        self, 
        category: DataCategory,
        organization_id: Optional[str] = None
    ) -> tuple:
        """
        Get collection name, query, and date field for a category.
        
        Args:
            category: The data category
            organization_id: Optional organization ID to filter by
            
        Returns:
            Tuple of (collection_name, query_dict, date_field)
        """
        base_query = {}
        if organization_id:
            base_query["organization_id"] = organization_id
        
        # Map categories to collections, queries, and date fields
        category_mapping = {
            DataCategory.SCAN_IMAGES: ("scans", base_query, "created_at"),
            DataCategory.REPORTS: ("reports", base_query, "created_at"),
            DataCategory.ANALYSIS_RESULTS: ("analysis_results", base_query, "created_at"),
            DataCategory.USER_DATA: ("users", {**base_query, "is_active": False}, "updated_at"),
            DataCategory.SYSTEM_LOGS: ("system_logs", base_query, "timestamp")
        }
        
        return category_mapping.get(category, (None, None, None))


# Singleton instance
_retention_manager = None

def get_retention_policy_manager() -> RetentionPolicyManager:
    """
    Get the retention policy manager singleton.
    
    Returns:
        RetentionPolicyManager: The manager instance
    """
    global _retention_manager
    if _retention_manager is None:
        _retention_manager = RetentionPolicyManager()
    return _retention_manager


async def apply_organization_retention_policies(
    organization_id: str,
    dry_run: bool = False
) -> Dict[str, Any]:
    """
    Apply all retention policies for a specific organization.
    
    Args:
        organization_id: The organization ID
        dry_run: If True, only report without deletion
        
    Returns:
        Dict with processing results
    """
    manager = get_retention_policy_manager()
    return await manager.apply_retention_policies(
        organization_id=organization_id,
        dry_run=dry_run
    )


async def schedule_retention_policy_runs():
    """
    Schedule regular application of retention policies.
    This should be called at application startup.
    """
    manager = get_retention_policy_manager()
    
    # Load custom policies from database
    await manager.load_custom_policies()
    
    # Run daily at a specific time (e.g., 3 AM)
    while True:
        now = datetime.utcnow()
        target_hour = 3  # 3 AM UTC
        
        # Calculate time until next run
        if now.hour >= target_hour:
            # If it's already past target hour, wait until tomorrow
            next_run = datetime(now.year, now.month, now.day, target_hour, 0, 0) + timedelta(days=1)
        else:
            # Wait until target hour today
            next_run = datetime(now.year, now.month, now.day, target_hour, 0, 0)
        
        seconds_to_wait = (next_run - now).total_seconds()
        
        logger.info(f"Scheduled next retention policy run in {seconds_to_wait/3600:.2f} hours")
        await asyncio.sleep(seconds_to_wait)
        
        logger.info("Applying retention policies...")
        try:
            result = await manager.apply_retention_policies()
            logger.info(f"Retention policy run complete. Processed: {result['processed_items']}, Deleted: {result['deleted_items']}")
        except Exception as e:
            logger.error(f"Error in scheduled retention policy run: {str(e)}")
