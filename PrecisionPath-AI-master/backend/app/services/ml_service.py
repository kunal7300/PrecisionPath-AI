import os
import shutil
from pathlib import Path
import httpx
import asyncio
from typing import List, Dict, Any

from ..models.scan import Scan, ScanStatus
from ..core.config import settings

async def process_scan(scan_id: str) -> Dict[str, Any]:
    """
    Process scan with ML model service
    This would typically be run in a background task or queue
    """
    try:
        # Get scan data
        scan = await Scan.get(scan_id)
        if not scan:
            return {"success": False, "error": "Scan not found"}
        
        # Update scan status to processing
        await Scan.update(scan_id, {"status": ScanStatus.PROCESSING})
        
        # Call ML service API
        async with httpx.AsyncClient() as client:
            # Prepare files
            files = []
            for file_path in scan.file_paths:
                file_name = os.path.basename(file_path)
                files.append(('files', (file_name, open(file_path, 'rb'))))
            
            # Make request to ML service
            response = await client.post(
                f"{settings.ML_SERVICE_URL}/predict",
                files=files,
                data={
                    "scan_type": scan.scan_type,
                    "scan_id": scan_id
                },
                timeout=300  # 5 minutes timeout for large scans
            )
            
            # Check response
            if response.status_code != 200:
                await Scan.update(scan_id, {"status": ScanStatus.ERROR})
                return {"success": False, "error": f"ML service error: {response.text}"}
            
            # Parse results
            result = response.json()
            
            # Update scan with results
            await Scan.update(scan_id, {
                "status": ScanStatus.COMPLETED,
                "findings": result.get("findings", []),
                "image_url": result.get("image_url"),
                "result_path": result.get("result_path"),
                "processed_at": asyncio.get_event_loop().time()
            })
            
            return {"success": True, "result": result}
            
    except Exception as e:
        # Log error
        print(f"Error processing scan {scan_id}: {str(e)}")
        
        # Update scan status to error
        try:
            await Scan.update(scan_id, {"status": ScanStatus.ERROR})
        except:
            pass
            
        return {"success": False, "error": str(e)}
