from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form, status, Query
from typing import List, Optional
import shutil
import os
from datetime import datetime
import uuid
from pathlib import Path

from ....core.security import get_current_user, get_current_admin_user
from ....models.user import User
from ....models.scan import Scan, ScanStatus, ScanType
from ....schemas.scan import ScanCreate, ScanUpdate, Scan as ScanSchema, ScanStats
from ....services.storage_service import store_scan_files
from ....services.ml_service import process_scan

router = APIRouter()

@router.post("/upload", response_model=ScanSchema)
async def upload_scan(
    patient_id: str = Form(...),
    scan_type: ScanType = Form(...),
    files: List[UploadFile] = File(...),
    additional_info: Optional[str] = Form(None),
    current_user: User = Depends(get_current_user)
):
    """
    Upload scan files for processing
    """
    # Create scan record in database
    scan_data = {
        "user_id": current_user.id,
        "patient_id": patient_id,
        "scan_type": scan_type,
        "additional_info": additional_info
    }
    
    scan = await Scan.create(scan_data)
    
    # Create directory for scan files
    scan_dir = Path(f"storage/scans/{scan.id}")
    scan_dir.mkdir(parents=True, exist_ok=True)
    
    # Save uploaded files
    file_paths = []
    for file in files:
        file_path = scan_dir / file.filename
        with file_path.open("wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
        file_paths.append(str(file_path))
    
    # Update scan with file paths
    await Scan.update(scan.id, {"file_paths": file_paths})
    
    # Start async processing (this would typically be done in a background task)
    # await process_scan(scan.id)
    
    # For now, immediately update to processing status
    await Scan.update(scan.id, {"status": ScanStatus.PROCESSING})
    
    # Return updated scan
    updated_scan = await Scan.get(scan.id)
    
    return {
        "id": updated_scan.id,
        "user_id": updated_scan.user_id,
        "patient_id": updated_scan.patient_id,
        "scan_type": updated_scan.scan_type,
        "status": updated_scan.status,
        "image_url": updated_scan.image_url,
        "findings": updated_scan.findings,
        "additional_info": updated_scan.additional_info,
        "created_at": updated_scan.created_at,
        "updated_at": updated_scan.updated_at,
        "processed_at": updated_scan.processed_at
    }

@router.get("/{scan_id}", response_model=ScanSchema)
async def get_scan(
    scan_id: str,
    current_user: User = Depends(get_current_user)
):
    """
    Get scan details by ID
    """
    scan = await Scan.get(scan_id)
    
    if not scan:
        raise HTTPException(status_code=404, detail="Scan not found")
    
    # Check if user has access to this scan
    if scan.user_id != current_user.id and current_user.role != "admin":
        raise HTTPException(status_code=403, detail="Not enough permissions")
    
    return {
        "id": scan.id,
        "user_id": scan.user_id,
        "patient_id": scan.patient_id,
        "scan_type": scan.scan_type,
        "status": scan.status,
        "image_url": scan.image_url,
        "findings": scan.findings,
        "additional_info": scan.additional_info,
        "created_at": scan.created_at,
        "updated_at": scan.updated_at,
        "processed_at": scan.processed_at
    }

@router.get("", response_model=List[ScanSchema])
async def list_scans(
    skip: int = 0,
    limit: int = Query(10, le=100),
    current_user: User = Depends(get_current_user)
):
    """
    List scans for the current user with pagination
    """
    if current_user.role == "admin":
        scans = await Scan.list_all(skip=skip, limit=limit)
    else:
        scans = await Scan.list_by_user(current_user.id, skip=skip, limit=limit)
    
    return [
        {
            "id": scan.id,
            "user_id": scan.user_id,
            "patient_id": scan.patient_id,
            "scan_type": scan.scan_type,
            "status": scan.status,
            "image_url": scan.image_url,
            "findings": scan.findings,
            "additional_info": scan.additional_info,
            "created_at": scan.created_at,
            "updated_at": scan.updated_at,
            "processed_at": scan.processed_at
        }
        for scan in scans
    ]

@router.get("/stats", response_model=ScanStats)
async def get_scan_stats(
    current_user: User = Depends(get_current_user)
):
    """
    Get scan statistics for the current user
    """
    from ..core.database import db
    
    # Get total scans
    total_scans = await Scan.count_by_user(current_user.id)
    
    # Get pending scans
    pending_scans = await db.db.scans.count_documents(
        {"user_id": current_user.id, "status": ScanStatus.PENDING}
    )
    
    # Get completed scans
    completed_scans = await db.db.scans.count_documents(
        {"user_id": current_user.id, "status": ScanStatus.COMPLETED}
    )
    
    # Get total findings
    findings_count = await Scan.count_findings_by_user(current_user.id)
    
    return {
        "total_scans": total_scans,
        "pending_scans": pending_scans,
        "completed_scans": completed_scans,
        "findings_count": findings_count
    }

@router.delete("/{scan_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_scan(
    scan_id: str,
    current_user: User = Depends(get_current_user)
):
    """
    Delete scan by ID
    """
    scan = await Scan.get(scan_id)
    
    if not scan:
        raise HTTPException(status_code=404, detail="Scan not found")
    
    # Check if user has access to delete this scan
    if scan.user_id != current_user.id and current_user.role != "admin":
        raise HTTPException(status_code=403, detail="Not enough permissions")
    
    # Delete scan files
    for file_path in scan.file_paths:
        try:
            os.remove(file_path)
        except:
            pass
    
    # Delete scan record
    from ..core.database import db
    await db.db.scans.delete_one({"_id": scan.id})
    
    return None
