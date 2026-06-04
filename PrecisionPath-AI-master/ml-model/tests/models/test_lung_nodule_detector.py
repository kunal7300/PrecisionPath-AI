import pytest
import numpy as np
from models.lung_nodule_detector import LungNoduleDetector

def test_lung_nodule_detector_initialization():
    """Test basic initialization of the detector"""
    detector = LungNoduleDetector()
    assert detector is not None
    assert detector.input_shape == (512, 512)
    assert detector.threshold == 0.5

def test_preprocess(sample_ct_image):
    """Test preprocessing of CT images"""
    detector = LungNoduleDetector()
    
    # Preprocess the sample image
    processed = detector.preprocess(sample_ct_image)
    
    # Check the output shape and values
    assert processed.shape[0] == 1  # Batch dimension
    assert processed.shape[1:3] == detector.input_shape  # Image dimensions
    
    # Check normalization (should be between 0 and 1)
    assert np.min(processed) >= 0
    assert np.max(processed) <= 1

def test_predict(sample_ct_image):
    """Test prediction on a sample CT image"""
    detector = LungNoduleDetector()
    
    # Preprocess and predict
    processed = detector.preprocess(sample_ct_image)
    prediction = detector.predict(processed)
    
    # Check prediction shape
    assert prediction.shape == detector.input_shape

def test_postprocess(sample_ct_image):
    """Test postprocessing of predictions"""
    detector = LungNoduleDetector()
    
    # Run the entire pipeline
    processed = detector.preprocess(sample_ct_image)
    prediction = detector.predict(processed)
    results = detector.postprocess(prediction)
    
    # Check the structure of the results
    assert "findings" in results
    assert "visualization" in results
    
    # Findings should be a list
    assert isinstance(results["findings"], list)
    
    # Visualization should be a numpy array with RGB channels
    assert isinstance(results["visualization"], np.ndarray)
    assert results["visualization"].shape[2] == 3  # RGB channels

def test_severity_determination():
    """Test determination of severity levels"""
    detector = LungNoduleDetector()
    
    # Test different combinations of size and confidence
    assert detector._determine_severity(25, 0.8) == "high"  # Large, high confidence
    assert detector._determine_severity(15, 0.6) == "medium"  # Medium, medium confidence
    assert detector._determine_severity(8, 0.4) == "low"  # Small, low confidence
