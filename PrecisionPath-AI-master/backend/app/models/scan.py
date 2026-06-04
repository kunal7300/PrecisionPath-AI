from datetime import datetime
from typing import List, Optional, Dict, Any, Union
from bson import ObjectId
from enum import Enum
import logging
from ..core.cache import get_from_instance_cache, set_in_instance_cache, invalidate_instance, cached_query

class ScanType(str, Enum):
    LUNG = "lung"
    BRAIN = "brain"
    CHEST = "chest"

class ScanStatus(str, Enum):
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    ERROR = "error"

class FindingSeverity(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"

class Scan:
    """Scan model for database interaction with caching support."""
    
    collection_name = "scans"
    # Define indexes for optimal querying
    indexes = [
        {"keys": [("user_id", 1), ("created_at", -1)], "name": "user_scans_by_date"},
        {"keys": [("patient_id", 1)], "name": "patient_scans"},
        {"keys": [("scan_type", 1)], "name": "scan_types"},
        {"keys": [("status", 1)], "name": "scan_status"}
    ]
      @classmethod
    async def setup_indexes(cls):
        """Set up database indexes for optimal performance."""
        from ..core.database import db
        
        # Create indexes defined in the class
        for index in cls.indexes:
            await db.db[cls.collection_name].create_index(
                index["keys"], 
                name=index["name"],
                background=True
            )
        
        logging.info(f"Created indexes for {cls.collection_name} collection")
    
    @classmethod
    async def get(cls, scan_id: str):
        """Get scan by ID with caching."""
        # Try to get from cache first
        cached_scan = await get_from_instance_cache(cls.collection_name, scan_id)
        if cached_scan:
            return cls(**cached_scan)
        
        # Not in cache, get from database
        from ..core.database import db
        try:
            scan_doc = await db.db[cls.collection_name].find_one({"_id": ObjectId(scan_id)})
            if scan_doc:
                # Store in cache for future requests
                await set_in_instance_cache(cls.collection_name, scan_id, scan_doc)
                return cls(**scan_doc)
        except Exception as e:
            logging.error(f"Error retrieving scan {scan_id}: {e}")
        
        return None
    
    @classmethod
    async def create(cls, scan_data):
        """Create new scan."""
        from ..core.database import db
        scan_data["created_at"] = datetime.utcnow()
        scan_data["updated_at"] = datetime.utcnow()
        scan_data["status"] = ScanStatus.PENDING
        
        try:
            result = await db.db[cls.collection_name].insert_one(scan_data)
            scan_data["_id"] = result.inserted_id
            
            # Store in cache
            await set_in_instance_cache(
                cls.collection_name, 
                str(result.inserted_id), 
                scan_data
            )
            
            return cls(**scan_data)
        except Exception as e:
            logging.error(f"Error creating scan: {e}")
            raise
    
    @classmethod
    async def update(cls, scan_id: str, update_data):
        """Update scan data."""
        from ..core.database import db
        update_data["updated_at"] = datetime.utcnow()
        
        try:
            result = await db.db[cls.collection_name].update_one(
                {"_id": ObjectId(scan_id)},
                {"$set": update_data}
            )
            
            # Invalidate the cache
            await invalidate_instance(cls.collection_name, scan_id)
            
            # Return updated document
            return await cls.get(scan_id)
        except Exception as e:
            logging.error(f"Error updating scan {scan_id}: {e}")
            raise
    
    @classmethod
    async def list_by_user(cls, user_id: str, skip=0, limit=100):
        """List scans for a specific user with pagination."""
        from ..core.database import db
        cursor = db.db[cls.collection_name].find(
            {"user_id": user_id}
        ).sort("created_at", -1).skip(skip).limit(limit)
        
        scans = []
        async for document in cursor:
            scans.append(cls(**document))
        return scans
    
    @classmethod
    async def list_all(cls, skip=0, limit=100):
        """List all scans with pagination."""
        from ..core.database import db
        cursor = db.db[cls.collection_name].find().sort("created_at", -1).skip(skip).limit(limit)
        
        scans = []
        async for document in cursor:
            scans.append(cls(**document))
        return scans
    
    @classmethod
    async def count_by_user(cls, user_id: str):
        """Count scans for a specific user."""
        from ..core.database import db
        return await db.db[cls.collection_name].count_documents({"user_id": user_id})
    
    @classmethod
    async def count_findings_by_user(cls, user_id: str):
        """Count findings for a specific user."""
        from ..core.database import db
        pipeline = [
            {"$match": {"user_id": user_id, "status": "completed"}},
            {"$project": {"findings_count": {"$size": {"$ifNull": ["$findings", []]}}}}
        ]
        cursor = db.db[cls.collection_name].aggregate(pipeline)
        total_findings = 0
        async for doc in cursor:
            total_findings += doc.get("findings_count", 0)
        return total_findings
    
    def __init__(self, **data):
        self.id = str(data.get("_id", ""))
        self.user_id = data.get("user_id", "")
        self.patient_id = data.get("patient_id", "")
        self.scan_type = data.get("scan_type", ScanType.LUNG)
        self.status = data.get("status", ScanStatus.PENDING)
        self.file_paths = data.get("file_paths", [])
        self.result_path = data.get("result_path", "")
        self.image_url = data.get("image_url", "")
        self.findings = data.get("findings", [])
        self.additional_info = data.get("additional_info", "")
        self.created_at = data.get("created_at")
        self.updated_at = data.get("updated_at")
        self.processed_at = data.get("processed_at")
