import os
import numpy as np
import pydicom
import cv2
from typing import List, Dict, Any
import logging
import asyncio
from pathlib import Path

async def process_dicom_files(file_paths: List[str]) -> Dict[str, Any]:
    """
    Process DICOM files to extract image data and metadata
    
    Args:
        file_paths: List of paths to DICOM files
        
    Returns:
        Dictionary containing processed image data and metadata
    """
    try:
        logging.info(f"Processing {len(file_paths)} DICOM files")
        
        # Load all DICOM files
        dicom_data = []
        for file_path in file_paths:
            # Process in a separate thread to avoid blocking
            loop = asyncio.get_event_loop()
            dicom_file = await loop.run_in_executor(None, pydicom.dcmread, file_path)
            dicom_data.append(dicom_file)
        
        # Sort by instance number if available
        sorted_dicom_data = sorted(dicom_data, key=lambda x: getattr(x, 'InstanceNumber', 0))
        
        # Extract study metadata
        metadata = extract_metadata(sorted_dicom_data[0])
        
        # Extract pixel data from all slices
        images = []
        for dicom_slice in sorted_dicom_data:
            # Convert pixel data to Hounsfield units (HU) if it's a CT scan
            pixel_data = dicom_slice.pixel_array
            
            if metadata["modality"] == "CT":
                pixel_data = convert_to_hounsfield_units(pixel_data, dicom_slice)
            
            # Normalize and preprocess image
            processed_image = preprocess_slice(pixel_data, metadata["modality"])
            images.append(processed_image)
        
        # Stack slices to form a 3D volume
        volume = np.stack(images)
        
        return {
            "volume": volume,
            "metadata": metadata
        }
    except Exception as e:
        logging.error(f"Error processing DICOM files: {str(e)}")
        raise

def extract_metadata(dicom_data: pydicom.dataset.FileDataset) -> Dict[str, Any]:
    """
    Extract relevant metadata from DICOM file
    
    Args:
        dicom_data: DICOM dataset
        
    Returns:
        Dictionary of metadata
    """
    metadata = {
        "patient_id": str(getattr(dicom_data, 'PatientID', 'Unknown')),
        "patient_name": str(getattr(dicom_data, 'PatientName', 'Unknown')),
        "study_date": str(getattr(dicom_data, 'StudyDate', 'Unknown')),
        "accession_number": str(getattr(dicom_data, 'AccessionNumber', 'Unknown')),
        "modality": str(getattr(dicom_data, 'Modality', 'Unknown')),
        "manufacturer": str(getattr(dicom_data, 'Manufacturer', 'Unknown')),
        "study_description": str(getattr(dicom_data, 'StudyDescription', 'Unknown')),
        "series_description": str(getattr(dicom_data, 'SeriesDescription', 'Unknown')),
        "pixel_spacing": getattr(dicom_data, 'PixelSpacing', [1.0, 1.0]),
    }
    
    # Add slice thickness if available
    if hasattr(dicom_data, 'SliceThickness'):
        metadata['slice_thickness'] = float(dicom_data.SliceThickness)
    else:
        metadata['slice_thickness'] = 1.0  # Default value
        
    return metadata

def convert_to_hounsfield_units(pixel_data: np.ndarray, dicom_slice: pydicom.dataset.FileDataset) -> np.ndarray:
    """
    Convert pixel data to Hounsfield units (HU) for CT scans
    
    Args:
        pixel_data: Raw pixel data
        dicom_slice: DICOM dataset
        
    Returns:
        Pixel data converted to HU
    """
    # Check if rescale slope and intercept are available
    rescale_slope = getattr(dicom_slice, 'RescaleSlope', 1)
    rescale_intercept = getattr(dicom_slice, 'RescaleIntercept', 0)
    
    # Apply rescaling formula: HU = pixel_value * slope + intercept
    hu_image = pixel_data * rescale_slope + rescale_intercept
    
    return hu_image

def preprocess_slice(pixel_data: np.ndarray, modality: str) -> np.ndarray:
    """
    Preprocess a single slice based on modality
    
    Args:
        pixel_data: Pixel data from DICOM file
        modality: Imaging modality (CT, MRI, etc.)
        
    Returns:
        Processed image slice
    """
    # Convert to float32
    image = pixel_data.astype(np.float32)
    
    # Apply modality-specific preprocessing
    if modality == "CT":
        # CT windowing (window center = 40, window width = 400) - Mediastinum window
        image = apply_windowing(image, 40, 400)
    elif modality == "MR":
        # Normalize to [0, 1]
        image = normalize_intensity(image)
        
        # Apply contrast enhancement
        image = enhance_contrast(image)
    
    # Ensure 8-bit image for visualization
    image = (image * 255).astype(np.uint8)
    
    return image

def apply_windowing(image: np.ndarray, window_center: float, window_width: float) -> np.ndarray:
    """
    Apply windowing to CT images
    
    Args:
        image: CT image in HU
        window_center: Window center in HU
        window_width: Window width in HU
        
    Returns:
        Windowed image normalized to [0, 1]
    """
    window_min = window_center - window_width / 2
    window_max = window_center + window_width / 2
    
    # Clip to window
    windowed = np.clip(image, window_min, window_max)
    
    # Normalize to [0, 1]
    normalized = (windowed - window_min) / (window_max - window_min)
    
    return normalized

def normalize_intensity(image: np.ndarray) -> np.ndarray:
    """
    Normalize image intensity to [0, 1]
    
    Args:
        image: Input image
        
    Returns:
        Normalized image
    """
    min_val = np.min(image)
    max_val = np.max(image)
    
    if max_val > min_val:
        normalized = (image - min_val) / (max_val - min_val)
    else:
        normalized = np.zeros_like(image)
    
    return normalized

def enhance_contrast(image: np.ndarray) -> np.ndarray:
    """
    Enhance the contrast of an image
    
    Args:
        image: Normalized input image
        
    Returns:
        Contrast-enhanced image
    """
    # Convert to 8-bit for CLAHE
    img_8bit = (image * 255).astype(np.uint8)
    
    # Apply CLAHE
    clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
    enhanced = clahe.apply(img_8bit)
    
    # Convert back to [0, 1] range
    return enhanced / 255.0
