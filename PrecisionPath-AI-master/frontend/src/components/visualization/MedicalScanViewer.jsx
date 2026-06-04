import React, { useState, useEffect, useRef } from 'react';
import PropTypes from 'prop-types';
import { histogramEqualization, applyWindowing, edgeDetection } from '../../utils/imageProcessing';

/**
 * MedicalScanViewer component for displaying medical images with AI visualization overlays
 * Supports both lung nodule detection results and brain tumor segmentation
 */
const MedicalScanViewer = ({ 
  originalImage, 
  visualizationData, 
  findings, 
  scanType 
}) => {
  const canvasRef = useRef(null);
  const [opacity, setOpacity] = useState(0.7);
  const [showVisualization, setShowVisualization] = useState(true);
  const [selectedFinding, setSelectedFinding] = useState(null);
  const [zoomLevel, setZoomLevel] = useState(1);
  const [position, setPosition] = useState({ x: 0, y: 0 });
  const [isDragging, setIsDragging] = useState(false);
  const [dragStart, setDragStart] = useState({ x: 0, y: 0 });
  
  // Image enhancement options
  const [enhancementMode, setEnhancementMode] = useState('none');
  const [windowCenter, setWindowCenter] = useState(127);
  const [windowWidth, setWindowWidth] = useState(255);
  const [showEnhancementControls, setShowEnhancementControls] = useState(false);
  const [processedImage, setProcessedImage] = useState(null);
  // Process image with selected enhancement
  useEffect(() => {
    if (!originalImage) return;
    
    const applyEnhancement = async () => {
      const img = new Image();
      img.src = originalImage;
      
      await new Promise((resolve) => {
        img.onload = resolve;
      });
      
      try {
        let result;
        
        switch (enhancementMode) {
          case 'equalize':
            result = await histogramEqualization(img);
            break;
          case 'window':
            result = await applyWindowing(img, windowCenter, windowWidth);
            break;
          case 'edges':
            result = await edgeDetection(img, 20, true);
            break;
          default:
            // No enhancement, use original
            setProcessedImage(null);
            return;
        }
        
        setProcessedImage(result);
      } catch (err) {
        console.error('Error applying image enhancement:', err);
        setProcessedImage(null);
      }
    };
    
    if (enhancementMode !== 'none') {
      applyEnhancement();
    } else {
      setProcessedImage(null);
    }
  }, [originalImage, enhancementMode, windowCenter, windowWidth]);

  // Load images when component mounts or props change
  useEffect(() => {
    if (!originalImage) return;
    
    const imgToUse = processedImage || originalImage;
    const originalImg = new Image();
    originalImg.src = imgToUse;
    originalImg.onload = () => renderCanvas(originalImg);
  }, [originalImage, processedImage, visualizationData, opacity, showVisualization, selectedFinding, zoomLevel, position]);

  const renderCanvas = (img) => {
    const canvas = canvasRef.current;
    if (!canvas) return;

    const ctx = canvas.getContext('2d');
    const { width, height } = img;

    // Set canvas dimensions to match image
    canvas.width = width;
    canvas.height = height;

    // Clear canvas
    ctx.clearRect(0, 0, canvas.width, canvas.height);

    // Apply zoom and position
    ctx.save();
    ctx.translate(position.x, position.y);
    ctx.scale(zoomLevel, zoomLevel);

    // Draw original image
    ctx.drawImage(img, 0, 0, width, height);

    // Draw visualization overlay if enabled
    if (showVisualization && visualizationData) {
      const visImg = new Image();
      visImg.src = visualizationData;
      ctx.globalAlpha = opacity;
      ctx.drawImage(visImg, 0, 0, width, height);
      ctx.globalAlpha = 1.0;
    }

    // Highlight selected finding if any
    if (selectedFinding && selectedFinding.coordinates) {
      const [x, y] = selectedFinding.coordinates;
      const radius = scanType === 'brain' ? 30 : 20;
      
      ctx.beginPath();
      ctx.arc(x, y, radius, 0, 2 * Math.PI);
      ctx.lineWidth = 3;
      ctx.strokeStyle = getSeverityColor(selectedFinding.severity);
      ctx.stroke();
      
      // Add label
      ctx.font = '16px Arial';
      ctx.fillStyle = getSeverityColor(selectedFinding.severity);
      ctx.fillText(`${selectedFinding.type} (${Math.round(selectedFinding.confidence)}%)`, 
                   x + radius + 5, y);
    }

    ctx.restore();
  };

  // Handle mouse events for panning and zooming
  const handleMouseDown = (e) => {
    setIsDragging(true);
    setDragStart({
      x: e.clientX - position.x,
      y: e.clientY - position.y
    });
  };

  const handleMouseMove = (e) => {
    if (isDragging) {
      setPosition({
        x: e.clientX - dragStart.x,
        y: e.clientY - dragStart.y
      });
    }
  };

  const handleMouseUp = () => {
    setIsDragging(false);
  };

  const handleZoom = (direction) => {
    if (direction === 'in' && zoomLevel < 3) {
      setZoomLevel(prev => Math.min(prev + 0.1, 3));
    } else if (direction === 'out' && zoomLevel > 0.5) {
      setZoomLevel(prev => Math.max(prev - 0.1, 0.5));
    } else if (direction === 'reset') {
      setZoomLevel(1);
      setPosition({ x: 0, y: 0 });
    }
  };

  // Helper function to get color based on severity
  const getSeverityColor = (severity) => {
    switch (severity) {
      case 'high':
        return '#dc2626'; // red-600
      case 'medium':
        return '#ea580c'; // orange-600
      case 'low':
        return '#ca8a04'; // yellow-600
      default:
        return '#2563eb'; // blue-600
    }
  };

  return (
    <div className="bg-white rounded-lg shadow overflow-hidden">
      <div className="px-6 py-4 border-b border-gray-200 flex justify-between items-center">
        <h3 className="text-lg font-medium text-gray-900">
          {scanType === 'brain' ? 'Brain MRI Analysis' : 'Lung CT Analysis'}
        </h3>
        <div className="flex space-x-2">
          <button 
            className="p-2 rounded hover:bg-gray-100"
            onClick={() => handleZoom('in')}
            title="Zoom in"
          >
            <svg xmlns="http://www.w3.org/2000/svg" className="h-5 w-5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 6v6m0 0v6m0-6h6m-6 0H6" />
            </svg>
          </button>
          <button 
            className="p-2 rounded hover:bg-gray-100"
            onClick={() => handleZoom('out')}
            title="Zoom out"
          >
            <svg xmlns="http://www.w3.org/2000/svg" className="h-5 w-5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M18 12H6" />
            </svg>
          </button>
          <button 
            className="p-2 rounded hover:bg-gray-100"
            onClick={() => handleZoom('reset')}
            title="Reset view"
          >
            <svg xmlns="http://www.w3.org/2000/svg" className="h-5 w-5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15" />
            </svg>
          </button>
        </div>
      </div>
      
      <div className="p-6">      <div className="mb-4 flex justify-between items-center flex-wrap gap-2">
        <div className="flex items-center">
          <input
            type="checkbox"
            id="show-visualization"
            checked={showVisualization}
            onChange={() => setShowVisualization(!showVisualization)}
            className="mr-2"
          />
          <label htmlFor="show-visualization" className="text-sm text-gray-700">
            Show AI Visualization
          </label>
        </div>
        
        <div className="flex items-center">
          <label htmlFor="enhancement-mode" className="text-sm text-gray-700 mr-2">
            Enhancement:
          </label>
          <select
            id="enhancement-mode"
            value={enhancementMode}
            onChange={(e) => setEnhancementMode(e.target.value)}
            className="text-sm border rounded p-1"
          >
            <option value="none">None</option>
            <option value="equalize">Contrast Enhancement</option>
            <option value="window">Window/Level</option>
            <option value="edges">Edge Detection</option>
          </select>
          
          {enhancementMode !== 'none' && (
            <button
              onClick={() => setShowEnhancementControls(!showEnhancementControls)}
              className="ml-2 p-1 rounded hover:bg-gray-100"
            >
              <svg xmlns="http://www.w3.org/2000/svg" className="h-4 w-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 6v6m0 0v6m0-6h6m-6 0H6" />
              </svg>
            </button>
          )}
        </div>
        
        {showVisualization && (
          <div className="flex items-center space-x-2">
            <span className="text-sm text-gray-700">Overlay Opacity:</span>
            <input
              type="range"
              min="0"
              max="1"
              step="0.05"
              value={opacity}
              onChange={(e) => setOpacity(parseFloat(e.target.value))}
              className="w-24"
            />
          </div>
        )}
      </div>
      
      {/* Enhancement controls */}
      {showEnhancementControls && enhancementMode === 'window' && (
        <div className="mb-4 p-3 bg-gray-50 rounded">
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div>
              <label className="block text-sm text-gray-700 mb-1">Window Center (Brightness): {windowCenter}</label>
              <input
                type="range"
                min="0"
                max="255"
                value={windowCenter}
                onChange={(e) => setWindowCenter(Number(e.target.value))}
                className="w-full"
              />
            </div>
            <div>
              <label className="block text-sm text-gray-700 mb-1">Window Width (Contrast): {windowWidth}</label>
              <input
                type="range"
                min="1"
                max="255"
                value={windowWidth}
                onChange={(e) => setWindowWidth(Number(e.target.value))}
                className="w-full"
              />
            </div>
          </div>
        </div>
      )}
        
        <div 
          className="relative border rounded overflow-hidden cursor-move"
          style={{ height: '500px', maxHeight: '70vh' }}
        >
          <canvas
            ref={canvasRef}
            onMouseDown={handleMouseDown}
            onMouseMove={handleMouseMove}
            onMouseUp={handleMouseUp}
            onMouseLeave={handleMouseUp}
            className="mx-auto"
          />
          {/* Loading fallback */}
          {!originalImage && (
            <div className="absolute inset-0 flex items-center justify-center bg-gray-100">
              <p className="text-gray-500">Loading image...</p>
            </div>
          )}
        </div>
        
        {findings && findings.length > 0 && (
          <div className="mt-6">
            <h4 className="font-medium mb-2">Detected Findings</h4>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
              {findings.map((finding, index) => (
                <div
                  key={index}
                  className={`p-3 border rounded cursor-pointer transition-all ${
                    selectedFinding === finding ? 'border-2 border-blue-500 bg-blue-50' : 'hover:bg-gray-50'
                  }`}
                  onClick={() => setSelectedFinding(finding === selectedFinding ? null : finding)}
                >
                  <div className="flex justify-between items-center">
                    <h5 className="font-medium">{finding.type}</h5>
                    <span className={`px-2 py-1 rounded text-xs text-white font-medium ${
                      finding.severity === 'high' ? 'bg-red-600' : 
                      finding.severity === 'medium' ? 'bg-orange-500' : 'bg-yellow-500'
                    }`}>
                      {finding.severity}
                    </span>
                  </div>
                  <p className="text-sm text-gray-700 mt-1">
                    {finding.description}
                  </p>
                  <div className="text-sm text-gray-500 mt-1">
                    Confidence: {Math.round(finding.confidence)}%
                  </div>
                </div>
              ))}
            </div>
          </div>
        )}
        
        <div className="mt-4 text-sm text-gray-500">
          <p>
            <strong>Navigation:</strong> Click and drag to move the image. Use the zoom controls to adjust the view.
            Click on findings to highlight their location in the scan.
          </p>
        </div>
      </div>
    </div>
  );
};

MedicalScanViewer.propTypes = {
  originalImage: PropTypes.string.isRequired,
  visualizationData: PropTypes.string,
  findings: PropTypes.arrayOf(
    PropTypes.shape({
      type: PropTypes.string.isRequired,
      description: PropTypes.string,
      coordinates: PropTypes.arrayOf(PropTypes.number),
      confidence: PropTypes.number,
      severity: PropTypes.oneOf(['low', 'medium', 'high'])
    })
  ),
  scanType: PropTypes.oneOf(['brain', 'lung']).isRequired
};

export default MedicalScanViewer;
