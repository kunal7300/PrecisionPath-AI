import sys
import os
import pytest
import numpy as np
from pathlib import Path
import shutil

# Add the parent directory to the Python path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

@pytest.fixture
def sample_ct_image():
    """Create a sample CT image for testing"""
    # Create a 512x512 synthetic CT scan slice
    image = np.zeros((512, 512), dtype=np.float32)
    
    # Add some basic shapes to simulate anatomical structures
    # Simulate lung areas (dark)
    center_x, center_y = 256, 256
    for i in range(image.shape[0]):
        for j in range(image.shape[1]):
            # Create a chest cavity shape
            dist_from_center = np.sqrt((i - center_y)**2 + (j - center_x)**2)
            if dist_from_center < 200:
                # Inside chest
                if 70 < dist_from_center < 180 and abs(j - center_x) > 40:
                    # Lung areas
                    image[i, j] = -800  # Air in HU
                else:
                    # Soft tissue
                    image[i, j] = 40  # Soft tissue in HU
                    
                    # Add spine at the back
                    if abs(j - center_x) < 20 and i > center_y + 50:
                        image[i, j] = 400  # Bone in HU
            else:
                # Outside the body
                image[i, j] = -1000  # Air in HU
    
    # Add a nodule in the right lung
    nodule_x, nodule_y = center_x + 100, center_y - 30
    for i in range(image.shape[0]):
        for j in range(image.shape[1]):
            dist = np.sqrt((i - nodule_y)**2 + (j - nodule_x)**2)
            if dist < 15:
                # Nodule (soft tissue density in lung)
                image[i, j] = max(image[i, j], 20 - dist/2)
    
    return image

@pytest.fixture
def sample_mri_image():
    """Create a sample MRI image for testing"""
    # Create a 256x256 synthetic MRI scan slice
    image = np.zeros((256, 256), dtype=np.float32)
    
    # Add some basic shapes to simulate brain structures
    center_x, center_y = 128, 128
    for i in range(image.shape[0]):
        for j in range(image.shape[1]):
            # Create a rounded shape for the head
            dist_from_center = np.sqrt((i - center_y)**2 + (j - center_x)**2)
            
            if dist_from_center < 110:
                # Inside head
                if dist_from_center < 90:
                    # Brain tissue
                    image[i, j] = 0.8  # Normalized intensity
                    
                    # Create ventricles
                    vent_dist = np.sqrt((i - center_y - 10)**2 + (j - center_x)**2/4)
                    if vent_dist < 15:
                        image[i, j] = 0.2  # CSF intensity
                else:
                    # Skull
                    image[i, j] = 0.5  # Skull intensity
    
    # Add a tumor in the right hemisphere
    tumor_x, tumor_y = center_x + 40, center_y - 20
    for i in range(image.shape[0]):
        for j in range(image.shape[1]):
            dist = np.sqrt((i - tumor_y)**2 + (j - tumor_x)**2)
            if dist < 20:
                # Tumor with irregular shape
                angle = np.arctan2(i - tumor_y, j - tumor_x)
                noise = np.cos(angle * 5) * 4
                if dist + noise < 18:
                    # Core of tumor
                    if dist < 10:
                        image[i, j] = 0.9  # Bright center
                    # Edge of tumor
                    else:
                        image[i, j] = 0.7  # Less bright periphery
    
    return image

@pytest.fixture
def temp_storage_dir():
    """Create a temporary directory for test storage"""
    temp_dir = Path("tests/temp_storage")
    if temp_dir.exists():
        shutil.rmtree(temp_dir)
    
    temp_dir.mkdir(parents=True)
    yield temp_dir
    
    # Clean up
    shutil.rmtree(temp_dir)
