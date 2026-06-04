import os
import numpy as np
import cv2
import logging
import asyncio
from typing import Dict, Any, List
from pathlib import Path
import matplotlib.pyplot as plt
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import letter
from reportlab.lib import colors
from datetime import datetime

from ..models.base_model import BaseModel

async def predict_scan(model: BaseModel, processed_data: Dict[str, Any]) -> Dict[str, Any]:
    """
    Make predictions on a processed scan
    
    Args:
        model: ML model to use for prediction
        processed_data: Processed scan data
        
    Returns:
        Prediction results
    """
    try:
        volume = processed_data["volume"]
        metadata = processed_data["metadata"]
        
        # For simplicity, we'll use the middle slice for brain tumor detection
        # In a real implementation, we would process the whole volume
        if len(volume.shape) == 3:
            middle_slice_idx = volume.shape[0] // 2
            slice_image = volume[middle_slice_idx]
        else:
            # Single slice
            slice_image = volume
        
        # Preprocess the slice for the model
        processed_slice = model.preprocess(slice_image)
        
        # Run prediction on the slice
        prediction = model.predict(processed_slice)
        
        # Postprocess the prediction
        results = model.postprocess(prediction)
        
        # Add metadata to results
        results["metadata"] = metadata
        
        # Save visualization (in a real system, this would go to a storage service)
        results_dir = Path(f"storage/results/{metadata['patient_id']}")
        results_dir.mkdir(parents=True, exist_ok=True)
        
        # Save visualization image
        if "visualization" in results:
            viz_path = results_dir / "visualization.png"
            cv2.imwrite(str(viz_path), results["visualization"])
            results["visualization_path"] = str(viz_path)
        
        return results
    except Exception as e:
        logging.error(f"Error during prediction: {str(e)}")
        raise

async def generate_report(prediction_results: Dict[str, Any], scan_id: str) -> str:
    """
    Generate a PDF report from prediction results
    
    Args:
        prediction_results: Model prediction results
        scan_id: Unique scan identifier
        
    Returns:
        Path to the generated PDF report
    """
    try:
        # Create directory for report
        report_dir = Path(f"storage/results/{scan_id}")
        report_dir.mkdir(parents=True, exist_ok=True)
        
        # Define report path
        report_path = report_dir / "report.pdf"
        
        # Create PDF canvas
        c = canvas.Canvas(str(report_path), pagesize=letter)
        width, height = letter
        
        # Add header
        c.setFont("Helvetica-Bold", 16)
        c.drawString(30, height - 50, "PrecisionPath AI - Medical Imaging Analysis Report")
        
        c.setFont("Helvetica", 12)
        c.drawString(30, height - 70, f"Scan ID: {scan_id}")
        c.drawString(30, height - 90, f"Date: {datetime.now().strftime('%Y-%m-%d %H:%M')}")
        
        # Add patient info
        metadata = prediction_results.get("metadata", {})
        c.setFont("Helvetica-Bold", 14)
        c.drawString(30, height - 130, "Patient Information")
        
        c.setFont("Helvetica", 12)
        c.drawString(30, height - 150, f"Patient ID: {metadata.get('patient_id', 'Unknown')}")
        c.drawString(30, height - 170, f"Patient Name: {metadata.get('patient_name', 'Unknown')}")
        c.drawString(30, height - 190, f"Study Date: {metadata.get('study_date', 'Unknown')}")
        c.drawString(30, height - 210, f"Modality: {metadata.get('modality', 'Unknown')}")
        c.drawString(30, height - 230, f"Study Description: {metadata.get('study_description', 'Unknown')}")
        
        # Add findings
        c.setFont("Helvetica-Bold", 14)
        c.drawString(30, height - 270, "Findings")
        
        findings = prediction_results.get("findings", [])
        if not findings:
            c.setFont("Helvetica", 12)
            c.drawString(30, height - 290, "No significant findings detected.")
            finding_y = height - 290
        else:
            finding_y = height - 290
            c.setFont("Helvetica", 12)
            for i, finding in enumerate(findings):
                severity = finding.get("severity", "unknown")
                severity_color = {
                    "low": colors.green,
                    "medium": colors.orange,
                    "high": colors.red
                }.get(severity, colors.black)
                
                c.setFillColor(severity_color)
                c.drawString(30, finding_y, f"{i+1}. {finding.get('type', 'Finding')}")
                c.setFillColor(colors.black)
                
                finding_y -= 20
                c.drawString(50, finding_y, f"Description: {finding.get('description', 'N/A')}")
                
                finding_y -= 20
                c.drawString(50, finding_y, f"Confidence: {finding.get('confidence', 0):.1f}%")
                
                finding_y -= 20
                c.drawString(50, finding_y, f"Severity: {severity.capitalize()}")
                
                finding_y -= 30
        
        # Add image if available
        if "visualization_path" in prediction_results:
            # Make sure we have enough space for the image, otherwise start a new page
            if finding_y < 300:
                c.showPage()
                finding_y = height - 50
                c.setFont("Helvetica-Bold", 14)
                c.drawString(30, finding_y, "Visualization")
                finding_y -= 30
            else:
                c.setFont("Helvetica-Bold", 14)
                c.drawString(30, finding_y, "Visualization")
                finding_y -= 30
            
            # Add visualization image
            viz_path = prediction_results["visualization_path"]
            if os.path.exists(viz_path):
                c.drawImage(viz_path, 30, finding_y - 300, width=300, height=300)
        
        # Add disclaimer
        c.showPage()
        c.setFont("Helvetica-Bold", 12)
        c.drawString(30, height - 50, "Disclaimer")
        c.setFont("Helvetica", 10)
        c.drawString(30, height - 70, "This report was generated by an AI system and should be reviewed by a qualified healthcare professional.")
        c.drawString(30, height - 90, "The findings in this report are suggestions only and should not be used as a substitute for professional medical advice.")
        
        # Save PDF
        c.save()
        
        logging.info(f"Report generated at {report_path}")
        
        return str(report_path)
    except Exception as e:
        logging.error(f"Error generating report: {str(e)}")
        raise
