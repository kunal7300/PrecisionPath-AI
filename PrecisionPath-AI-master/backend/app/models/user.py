"""
User Model for PrecisionPath AI

This module provides the User model for interacting with the user collection in the database,
including profile image handling with the storage service abstraction.
"""

from datetime import datetime, timedelta
from typing import List, Optional, Dict, Any, Union
from bson import ObjectId
import re
import uuid

from ..core.error_handling import BadRequestException, NotFoundException
from ..core.storage import get_storage_service, FileData

class PyObjectId(ObjectId):
    @classmethod
    def __get_validators__(cls):
        yield cls.validate

    @classmethod
    def validate(cls, v):
        if not ObjectId.is_valid(v):
            raise ValueError("Invalid ObjectId")
        return ObjectId(v)

    @classmethod
    def __modify_schema__(cls, field_schema):
        field_schema.update(type="string")


class User:
    """User model for database interaction."""
    
    collection_name = "users"
    
    # Constants for validation
    EMAIL_REGEX = re.compile(r"^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$")
    PASSWORD_MIN_LENGTH = 8
    MAX_NAME_LENGTH = 50
    
    # Storage paths
    PROFILE_IMAGES_PATH = "profile_images"
    
    @classmethod
    async def get(cls, user_id: str):
        """Get user by ID."""
        from ..core.database import db
        
        try:
            user_doc = await db.db[cls.collection_name].find_one({"_id": ObjectId(user_id)})
        except Exception as e:
            raise NotFoundException(f"User not found: {user_id}") from e
            
        if user_doc:
            return cls(**user_doc)
        return None
    
    @classmethod
    async def get_by_email(cls, email: str):
        """Get user by email."""
        from ..core.database import db
        
        if not cls.is_valid_email(email):
            raise BadRequestException("Invalid email format")
            
        user_doc = await db.db[cls.collection_name].find_one({"email": email})
        if user_doc:
            return cls(**user_doc)
        return None
    
    @classmethod
    async def create(cls, user_data):
        """Create new user."""
        from ..core.database import db
        
        # Validate required fields
        cls.validate_user_data(user_data)
        
        # Check if email already exists
        existing_user = await cls.get_by_email(user_data["email"])
        if existing_user:
            raise BadRequestException("Email already registered")
            
        # Set timestamps
        user_data["created_at"] = datetime.utcnow()
        user_data["updated_at"] = datetime.utcnow()
        
        # Set default avatar if not provided
        if "profile_image_path" not in user_data:
            user_data["profile_image_path"] = None
        
        result = await db.db[cls.collection_name].insert_one(user_data)
        user_data["_id"] = result.inserted_id
        return cls(**user_data)
    
    @classmethod
    async def update(cls, user_id: str, update_data):
        """Update user data."""
        from ..core.database import db
        
        # Validate the user exists
        user = await cls.get(user_id)
        if not user:
            raise NotFoundException(f"User not found: {user_id}")
        
        # Validate fields being updated
        if "email" in update_data and not cls.is_valid_email(update_data["email"]):
            raise BadRequestException("Invalid email format")
            
        if "email" in update_data and update_data["email"] != user.email:
            # Check if new email already exists
            existing_user = await cls.get_by_email(update_data["email"])
            if existing_user:
                raise BadRequestException("Email already registered by another user")
        
        update_data["updated_at"] = datetime.utcnow()
        result = await db.db[cls.collection_name].update_one(
            {"_id": ObjectId(user_id)},
            {"$set": update_data}
        )
        
        if result.matched_count == 0:
            raise NotFoundException(f"User not found: {user_id}")
            
        return await cls.get(user_id)
    
    @classmethod
    async def delete(cls, user_id: str):
        """Delete user and associated data."""
        from ..core.database import db
        
        # Get user first to check it exists
        user = await cls.get(user_id)
        if not user:
            raise NotFoundException(f"User not found: {user_id}")
        
        # Delete profile image if it exists
        if user.profile_image_path:
            storage = get_storage_service()
            try:
                await storage.delete_file(user.profile_image_path)
            except Exception:
                # Log but continue with user deletion
                pass
        
        # Delete user record
        result = await db.db[cls.collection_name].delete_one({"_id": ObjectId(user_id)})
        if result.deleted_count == 0:
            raise NotFoundException(f"User not found: {user_id}")
    
    @classmethod
    async def list(cls, skip=0, limit=100, filters=None):
        """
        List users with pagination and optional filtering.
        
        Args:
            skip: Number of records to skip
            limit: Maximum number of records to return
            filters: Optional dictionary of filters
        """
        from ..core.database import db
        
        # Apply filters if provided
        query = filters or {}
        
        # Add pagination
        cursor = db.db[cls.collection_name].find(query).skip(skip).limit(limit)
        users = []
        async for document in cursor:
            users.append(cls(**document))
        
        # Get total count for pagination metadata
        total = await db.db[cls.collection_name].count_documents(query)
        
        return {
            "items": users,
            "total": total,
            "page": skip // limit + 1 if limit > 0 else 1,
            "pages": (total + limit - 1) // limit if limit > 0 else 1
        }
    
    @classmethod
    async def upload_profile_image(cls, user_id: str, image_data: FileData, filename: str):
        """
        Upload and associate profile image with user.
        
        Args:
            user_id: User ID
            image_data: The image file data
            filename: Original filename
            
        Returns:
            Updated user object
        """
        # Get storage service
        storage = get_storage_service()
        
        # Get user first to check it exists
        user = await cls.get(user_id)
        if not user:
            raise NotFoundException(f"User not found: {user_id}")
        
        # Delete old profile image if it exists
        if user.profile_image_path:
            try:
                await storage.delete_file(user.profile_image_path)
            except Exception:
                # Log but continue with new upload
                pass
        
        # Generate a unique filename
        file_extension = filename.split('.')[-1] if '.' in filename else 'jpg'
        unique_filename = f"{user_id}_{uuid.uuid4()}.{file_extension}"
        
        # Define storage path
        profile_image_path = f"{cls.PROFILE_IMAGES_PATH}/{unique_filename}"
        
        # Upload the image
        await storage.store_file(
            image_data, 
            profile_image_path, 
            content_type=f"image/{file_extension}"
        )
        
        # Update user with new profile image path
        return await cls.update(user_id, {"profile_image_path": profile_image_path})
    
    @classmethod
    async def get_profile_image_url(cls, user_id: str, expires_in=3600):
        """
        Get a URL for the user's profile image.
        
        Args:
            user_id: User ID
            expires_in: URL expiration time in seconds
            
        Returns:
            URL to the profile image or None if no image exists
        """
        # Get storage service
        storage = get_storage_service()
        
        # Get user first to check it exists
        user = await cls.get(user_id)
        if not user or not user.profile_image_path:
            return None
        
        # Generate a URL for the image
        return storage.get_url(user.profile_image_path, expires_in)
    
    @classmethod
    def validate_user_data(cls, user_data):
        """
        Validate user data fields.
        
        Args:
            user_data: Dictionary of user data
            
        Raises:
            BadRequestException: If validation fails
        """
        # Check required fields
        for field in ["email", "first_name", "last_name"]:
            if field not in user_data or not user_data[field]:
                raise BadRequestException(f"Missing required field: {field}")
        
        # Validate email format
        if not cls.is_valid_email(user_data["email"]):
            raise BadRequestException("Invalid email format")
        
        # Validate name length
        if len(user_data.get("first_name", "")) > cls.MAX_NAME_LENGTH:
            raise BadRequestException(f"First name too long, maximum {cls.MAX_NAME_LENGTH} characters")
            
        if len(user_data.get("last_name", "")) > cls.MAX_NAME_LENGTH:
            raise BadRequestException(f"Last name too long, maximum {cls.MAX_NAME_LENGTH} characters")
    
    @classmethod
    def is_valid_email(cls, email):
        """
        Validate email format.
        
        Args:
            email: Email to validate
            
        Returns:
            bool: True if valid, False otherwise
        """
        return bool(cls.EMAIL_REGEX.match(email))
    
    def __init__(self, **data):
        self.id = str(data.get("_id", ""))
        self.email = data.get("email", "")
        self.first_name = data.get("first_name", "")
        self.last_name = data.get("last_name", "")
        self.hashed_password = data.get("hashed_password", "")
        self.role = data.get("role", "user")
        self.is_active = data.get("is_active", True)
        self.custom_permissions = data.get("custom_permissions", [])
        self.created_at = data.get("created_at")
        self.updated_at = data.get("updated_at")
        self.profile_image_path = data.get("profile_image_path")
        self.last_login = data.get("last_login")
        self.data_consent = data.get("data_consent", False)
        self.data_retention_policy_accepted = data.get("data_retention_policy_accepted", False)
        self.organization_id = data.get("organization_id")
        self.settings = data.get("settings", {})
        
    def has_permission(self, permission):
        """
        Check if user has a specific permission.
        
        Args:
            permission: The permission to check
            
        Returns:
            bool: True if the user has the permission, False otherwise
        """
        from ..schemas.user import ROLE_PERMISSIONS, Permission, UserRole
        
        # Admin always has all permissions
        if self.role == "admin" or self.role == UserRole.admin:
            return True
            
        # Inactive users have no permissions
        if not self.is_active:
            return False
            
        # Convert string role to enum if necessary
        user_role = self.role
        if isinstance(self.role, str):
            try:
                user_role = UserRole(self.role)
            except ValueError:
                return False
            
        # Check if permission is in role's default permissions
        if permission in ROLE_PERMISSIONS.get(user_role, set()):
            return True
            
        # Check custom permissions
        return permission in self.custom_permissions
        
    def get_full_name(self):
        """Get the user's full name."""
        return f"{self.first_name} {self.last_name}".strip()
        
    def to_dict(self, exclude_sensitive=True):
        """
        Convert user to dictionary representation.
        
        Args:
            exclude_sensitive: Whether to exclude sensitive fields
            
        Returns:
            dict: User data dictionary
        """
        user_dict = {
            "id": self.id,
            "email": self.email,
            "first_name": self.first_name,
            "last_name": self.last_name,
            "full_name": self.get_full_name(),
            "role": self.role,
            "is_active": self.is_active,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
            "last_login": self.last_login.isoformat() if self.last_login else None,
            "has_profile_image": bool(self.profile_image_path),
            "organization_id": self.organization_id,
            "settings": self.settings
        }
        
        if not exclude_sensitive:
            user_dict.update({
                "custom_permissions": self.custom_permissions,
                "profile_image_path": self.profile_image_path,
                "data_consent": self.data_consent,
                "data_retention_policy_accepted": self.data_retention_policy_accepted
            })
            
        return user_dict
