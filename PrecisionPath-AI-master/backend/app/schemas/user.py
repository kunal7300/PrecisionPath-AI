from typing import Optional, List, Set
from pydantic import BaseModel, Field, EmailStr, validator
from datetime import datetime
from enum import Enum
from bson import ObjectId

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

class UserRole(str, Enum):
    ADMIN = "admin"
    PHYSICIAN = "physician"
    TECHNICIAN = "technician"
    RESEARCHER = "researcher"
    USER = "user"

class Permission(str, Enum):
    # Scan permissions
    UPLOAD_SCAN = "upload:scan"
    VIEW_SCAN = "view:scan"
    ANALYZE_SCAN = "analyze:scan"
    EXPORT_SCAN = "export:scan"
    DELETE_SCAN = "delete:scan"
    
    # User management
    MANAGE_USERS = "manage:users"
    VIEW_USERS = "view:users"
    
    # System permissions
    VIEW_ANALYTICS = "view:analytics"
    CONFIGURE_SYSTEM = "configure:system"
    
    # ML Model permissions
    TRAIN_MODEL = "train:model"
    VIEW_MODEL_DETAILS = "view:model:details"

# Default role permissions
ROLE_PERMISSIONS = {
    UserRole.ADMIN: {
        Permission.UPLOAD_SCAN, Permission.VIEW_SCAN, Permission.ANALYZE_SCAN,
        Permission.EXPORT_SCAN, Permission.DELETE_SCAN, Permission.MANAGE_USERS,
        Permission.VIEW_USERS, Permission.VIEW_ANALYTICS, Permission.CONFIGURE_SYSTEM,
        Permission.TRAIN_MODEL, Permission.VIEW_MODEL_DETAILS
    },
    UserRole.PHYSICIAN: {
        Permission.UPLOAD_SCAN, Permission.VIEW_SCAN, Permission.ANALYZE_SCAN,
        Permission.EXPORT_SCAN, Permission.VIEW_USERS
    },
    UserRole.TECHNICIAN: {
        Permission.UPLOAD_SCAN, Permission.VIEW_SCAN
    },
    UserRole.RESEARCHER: {
        Permission.VIEW_SCAN, Permission.ANALYZE_SCAN, Permission.VIEW_MODEL_DETAILS,
        Permission.TRAIN_MODEL
    },
    UserRole.USER: {
        Permission.VIEW_SCAN
    }
}

class UserBase(BaseModel):
    email: EmailStr
    first_name: str
    last_name: str
    is_active: bool = True
    role: UserRole = UserRole.USER
    custom_permissions: Optional[List[str]] = []

class UserCreate(UserBase):
    password: str

class UserUpdate(BaseModel):
    email: Optional[EmailStr] = None
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    is_active: Optional[bool] = None
    password: Optional[str] = None
    role: Optional[str] = None

class UserInDB(UserBase):
    id: PyObjectId = Field(default_factory=PyObjectId, alias="_id")
    hashed_password: str
    created_at: datetime
    updated_at: datetime

    class Config:
        allow_population_by_field_name = True
        arbitrary_types_allowed = True
        json_encoders = {ObjectId: str}

class User(UserBase):
    id: str
    created_at: datetime
    updated_at: datetime

    class Config:
        orm_mode = True
