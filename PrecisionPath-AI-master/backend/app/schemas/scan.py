from pydantic import BaseModel, Field
from typing import List, Optional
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

class Finding(BaseModel):
    type: str
    description: str
    coordinates: Optional[List[float]] = None
    confidence: float
    severity: FindingSeverity

class ScanBase(BaseModel):
    patient_id: str
    scan_type: ScanType
    additional_info: Optional[str] = None

class ScanCreate(ScanBase):
    pass

class ScanUpdate(BaseModel):
    patient_id: Optional[str] = None
    scan_type: Optional[ScanType] = None
    status: Optional[ScanStatus] = None
    result_path: Optional[str] = None
    image_url: Optional[str] = None
    findings: Optional[List[Finding]] = None
    additional_info: Optional[str] = None

class ScanInDB(ScanBase):
    id: PyObjectId = Field(default_factory=PyObjectId, alias="_id")
    user_id: str
    status: ScanStatus = ScanStatus.PENDING
    file_paths: List[str] = []
    result_path: Optional[str] = None
    image_url: Optional[str] = None
    findings: List[Finding] = []
    created_at: datetime
    updated_at: datetime
    processed_at: Optional[datetime] = None

    class Config:
        allow_population_by_field_name = True
        arbitrary_types_allowed = True
        json_encoders = {ObjectId: str}

class Scan(ScanBase):
    id: str
    user_id: str
    status: ScanStatus
    image_url: Optional[str] = None
    findings: List[Finding] = []
    created_at: datetime
    updated_at: datetime
    processed_at: Optional[datetime] = None

    class Config:
        orm_mode = True

class ScanStats(BaseModel):
    total_scans: int = 0
    pending_scans: int = 0
    completed_scans: int = 0
    findings_count: int = 0
