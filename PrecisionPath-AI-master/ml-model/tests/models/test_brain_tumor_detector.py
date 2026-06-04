import pytest
import numpy as np
from models.brain_tumor_detector import BrainTumorDetector

def test_brain_tumor_detector_initialization():
    """Test basic initialization of the detector"""
    detector = BrainTumorDetector()
    assert detector is not None
    assert detector.input_shape == (256, 256)
    assert detector.threshold == 0.5

def test_preprocess(sample_mri_image):
    """Test preprocessing of MRI images"""
    detector = BrainTumorDetector()
    
    # Preprocess the sample image
    processed = detector.preprocess(sample_mri_image)
    
    # Check the output shape
    assert len(processed.shape) == 4  # Should have batch and channel dimensions
    assert processed.shape[0] == 1  # Batch dimension
    assert processed.shape[1:3] == detector.input_shape  # Image dimensions
    
    # Check normalization (should be between 0 and 1)
    assert np.min(processed) >= 0
    assert np.max(processed) <= 1

def test_predict(sample_mri_image):
    """Test prediction on a sample MRI image"""
    detector = BrainTumorDetector()
    
    # Preprocess and predict
    processed = detector.preprocess(sample_mri_image)
    prediction = detector.predict(processed)
    
    # Check prediction structure
    assert isinstance(prediction, dict)
    assert "segmentation" in prediction
    assert "probability" in prediction
    assert "has_tumor" in prediction
    
    # Check prediction shapes
    assert prediction["segmentation"].shape == detector.input_shape
    assert prediction["probability"].shape == detector.input_shape

def test_postprocess(sample_mri_image):
    """Test postprocessing of predictions"""
    detector = BrainTumorDetector()
    
    # Run the entire pipeline
    processed = detector.preprocess(sample_mri_image)
    prediction = detector.predict(processed)
    results = detector.postprocess(prediction)
    
    # Check the structure of the results
    assert "findings" in results
    assert "visualization" in results
    assert "has_tumor" in results
    
    # Findings should be a list
    assert isinstance(results["findings"], list)
    
    # If there's a tumor, check finding structure
    if results["has_tumor"] and results["findings"]:
        finding = results["findings"][0]
        assert "type" in finding
        assert finding["type"] == "Brain Tumor"
        assert "confidence" in finding
        assert "severity" in finding
        assert "coordinates" in finding
        
    # Visualization should be a numpy array with RGB channels
    assert isinstance(results["visualization"], np.ndarray)
    assert results["visualization"].shape[2] == 3  # RGB channels

def test_severity_determination():
    """Test determination of severity levels"""
    detector = BrainTumorDetector()
    
    # Test different combinations of size and confidence
    assert detector._determine_severity(0.06, 0.85) == "high"  # Large, high confidence
    assert detector._determine_severity(0.03, 0.75) == "medium"  # Medium, medium confidence
    assert detector._determine_severity(0.01, 0.65) == "low"  # Small, low confidence