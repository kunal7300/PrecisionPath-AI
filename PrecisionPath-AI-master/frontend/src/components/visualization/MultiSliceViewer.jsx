import React, { useState, useEffect, useRef } from 'react';
import PropTypes from 'prop-types';

/**
 * MultiSliceViewer component for displaying and navigating through a series of medical
 * image slices (e.g., CT or MRI series)
 */
const MultiSliceViewer = ({
  slices,
  findings,
  scanType,
  viewPlane = 'axial'
}) => {
  const [currentSliceIndex, setCurrentSliceIndex] = useState(0);
  const [playing, setPlaying] = useState(false);
  const [playSpeed, setPlaySpeed] = useState(200); // ms per slice
  const [brightness, setBrightness] = useState(100);
  const [contrast, setContrast] = useState(100);
  const [showControls, setShowControls] = useState(true);
  const [showFindings, setShowFindings] = useState(true);
  
  const canvasRef = useRef(null);
  const playTimerRef = useRef(null);

  useEffect(() => {
    if (!slices || slices.length === 0) return;
    drawCurrentSlice();
  }, [currentSliceIndex, slices, brightness, contrast, showFindings]);

  useEffect(() => {
    if (playing) {
      playTimerRef.current = setInterval(() => {
        setCurrentSliceIndex(prevIndex => {
          const nextIndex = prevIndex + 1;
          if (nextIndex >= slices.length) {
            return 0; // Loop back to beginning
          }
          return nextIndex;
        });
      }, playSpeed);
    } else if (playTimerRef.current) {
      clearInterval(playTimerRef.current);
    }

    // Clean up on unmount
    return () => {
      if (playTimerRef.current) {
        clearInterval(playTimerRef.current);
      }
    };
  }, [playing, playSpeed, slices]);

  const drawCurrentSlice = () => {
    if (!slices || slices.length === 0 || !canvasRef.current) return;

    const canvas = canvasRef.current;
    const ctx = canvas.getContext('2d');
    const currentSlice = slices[currentSliceIndex];

    if (!currentSlice) return;

    // Load the slice image
    const img = new Image();
    img.onload = () => {
      // Set canvas size to match the image
      canvas.width = img.width;
      canvas.height = img.height;

      // Clear canvas
      ctx.clearRect(0, 0, canvas.width, canvas.height);

      // Apply brightness and contrast
      ctx.filter = `brightness(${brightness}%) contrast(${contrast}%)`;
      ctx.drawImage(img, 0, 0);
      ctx.filter = 'none';

      // Draw findings if enabled
      if (showFindings && findings && findings.length > 0) {
        drawFindings(ctx, canvas.width, canvas.height);
      }
    };

    // Handle error loading the image
    img.onerror = () => {
      console.error(`Failed to load slice image at index ${currentSliceIndex}`);
      ctx.clearRect(0, 0, canvas.width, canvas.height);
      ctx.font = '16px Arial';
      ctx.fillStyle = 'red';
      ctx.fillText('Error loading image', 10, 50);
    };

    // Set the source of the image (assuming slices are data URLs or URLs)
    img.src = currentSlice.imageUrl || currentSlice;
  };

  const drawFindings = (ctx, width, height) => {
    const relevantFindings = findings.filter(finding => {
      // Check if finding is relevant to the current slice
      if (finding.sliceIndex !== undefined) {
        return finding.sliceIndex === currentSliceIndex;
      }
      
      // If no specific slice is mentioned, assume it's relevant to all slices
      return true;
    });

    relevantFindings.forEach(finding => {
      if (!finding.coordinates) return;

      const [x, y] = finding.coordinates;
      const radius = 10;

      // Draw circle around finding
      ctx.beginPath();
      ctx.arc(x, y, radius, 0, 2 * Math.PI);
      ctx.strokeStyle = getSeverityColor(finding.severity);
      ctx.lineWidth = 2;
      ctx.stroke();

      // Add label
      ctx.font = '14px Arial';
      ctx.fillStyle = getSeverityColor(finding.severity);
      ctx.fillText(finding.type, x + radius + 5, y);
    });
  };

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

  const handleSliderChange = (e) => {
    setCurrentSliceIndex(Number(e.target.value));
  };

  const togglePlay = () => {
    setPlaying(!playing);
  };

  const handleSpeedChange = (e) => {
    setPlaySpeed(Number(e.target.value));
  };

  if (!slices || slices.length === 0) {
    return (
      <div className="bg-gray-100 p-6 rounded text-center">
        <p className="text-gray-700">No slice data available</p>
      </div>
    );
  }

  return (
    <div className="bg-white rounded-lg shadow overflow-hidden">
      <div className="px-6 py-4 border-b border-gray-200 flex justify-between items-center">
        <h3 className="text-lg font-medium text-gray-900">
          {scanType === 'brain' ? 'Brain MRI Series' : 'CT Scan Series'}
        </h3>
        <button 
          onClick={() => setShowControls(!showControls)}
          className="p-2 rounded hover:bg-gray-100 text-sm text-gray-700 flex items-center"
        >
          {showControls ? 'Hide Controls' : 'Show Controls'}
          <svg xmlns="http://www.w3.org/2000/svg" className="h-4 w-4 ml-1" viewBox="0 0 20 20" fill="currentColor">
            {showControls ? (
              <path fillRule="evenodd" d="M5.293 7.293a1 1 0 011.414 0L10 10.586l3.293-3.293a1 1 0 111.414 1.414l-4 4a1 1 0 01-1.414 0l-4-4a1 1 0 010-1.414z" clipRule="evenodd" />
            ) : (
              <path fillRule="evenodd" d="M14.707 12.707a1 1 0 01-1.414 0L10 9.414l-3.293 3.293a1 1 0 01-1.414-1.414l4-4a1 1 0 011.414 0l4 4a1 1 0 010 1.414z" clipRule="evenodd" />
            )}
          </svg>
        </button>
      </div>
      
      <div className="p-6">
        {/* Slice canvas */}
        <div className="flex justify-center mb-4">
          <div className="relative border rounded overflow-hidden">
            <canvas
              ref={canvasRef}
              className="max-w-full"
              style={{ minHeight: '300px', background: '#000' }}
            />
            
            {/* Slice info overlay */}
            <div className="absolute top-2 left-2 bg-black bg-opacity-70 text-white px-2 py-1 rounded text-sm">
              Slice {currentSliceIndex + 1} / {slices.length}
            </div>
            
            {/* Play/pause button overlay */}
            <button 
              className="absolute bottom-2 right-2 bg-black bg-opacity-70 p-2 rounded-full"
              onClick={togglePlay}
            >
              {playing ? (
                <svg xmlns="http://www.w3.org/2000/svg" className="h-6 w-6 text-white" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M10 9v6m4-6v6m7-3a9 9 0 11-18 0 9 9 0 0118 0z" />
                </svg>
              ) : (
                <svg xmlns="http://www.w3.org/2000/svg" className="h-6 w-6 text-white" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M14.752 11.168l-3.197-2.132A1 1 0 0010 9.87v4.263a1 1 0 001.555.832l3.197-2.132a1 1 0 000-1.664z" />
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
                </svg>
              )}
            </button>
          </div>
        </div>
        
        {/* Controls panel */}
        {showControls && (
          <div className="bg-gray-50 p-4 rounded-lg">
            <div className="mb-4">
              <label className="block text-sm font-medium text-gray-700 mb-1">
                Navigate Slices
              </label>
              <div className="flex items-center">
                <button 
                  className="p-1 rounded-full border border-gray-300 hover:bg-gray-100 mr-2"
                  onClick={() => setCurrentSliceIndex(Math.max(0, currentSliceIndex - 1))}
                  disabled={currentSliceIndex === 0}
                >
                  <svg xmlns="http://www.w3.org/2000/svg" className="h-5 w-5" viewBox="0 0 20 20" fill="currentColor">
                    <path fillRule="evenodd" d="M12.707 5.293a1 1 0 010 1.414L9.414 10l3.293 3.293a1 1 0 01-1.414 1.414l-4-4a1 1 0 010-1.414l4-4a1 1 0 011.414 0z" clipRule="evenodd" />
                  </svg>
                </button>
                <input
                  type="range"
                  min="0"
                  max={slices.length - 1}
                  value={currentSliceIndex}
                  onChange={handleSliderChange}
                  className="w-full h-2 bg-gray-200 rounded-lg appearance-none cursor-pointer"
                />
                <button 
                  className="p-1 rounded-full border border-gray-300 hover:bg-gray-100 ml-2"
                  onClick={() => setCurrentSliceIndex(Math.min(slices.length - 1, currentSliceIndex + 1))}
                  disabled={currentSliceIndex === slices.length - 1}
                >
                  <svg xmlns="http://www.w3.org/2000/svg" className="h-5 w-5" viewBox="0 0 20 20" fill="currentColor">
                    <path fillRule="evenodd" d="M7.293 14.707a1 1 0 010-1.414L10.586 10 7.293 6.707a1 1 0 011.414-1.414l4 4a1 1 0 010 1.414l-4 4a1 1 0 01-1.414 0z" clipRule="evenodd" />
                  </svg>
                </button>
              </div>
            </div>
            
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">
                  Speed: {playSpeed}ms per slice
                </label>
                <input
                  type="range"
                  min="50"
                  max="1000"
                  step="50"
                  value={playSpeed}
                  onChange={handleSpeedChange}
                  className="w-full h-2 bg-gray-200 rounded-lg appearance-none cursor-pointer"
                />
              </div>
              
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">
                  Findings Overlay
                </label>
                <div className="flex items-center">
                  <input
                    type="checkbox"
                    id="show-findings"
                    checked={showFindings}
                    onChange={() => setShowFindings(!showFindings)}
                    className="h-4 w-4 text-blue-600 border-gray-300 rounded"
                  />
                  <label htmlFor="show-findings" className="ml-2 block text-sm text-gray-900">
                    Show findings
                  </label>
                </div>
              </div>
              
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">
                  Brightness: {brightness}%
                </label>
                <input
                  type="range"
                  min="50"
                  max="150"
                  value={brightness}
                  onChange={(e) => setBrightness(Number(e.target.value))}
                  className="w-full h-2 bg-gray-200 rounded-lg appearance-none cursor-pointer"
                />
              </div>
              
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">
                  Contrast: {contrast}%
                </label>
                <input
                  type="range"
                  min="50"
                  max="150"
                  value={contrast}
                  onChange={(e) => setContrast(Number(e.target.value))}
                  className="w-full h-2 bg-gray-200 rounded-lg appearance-none cursor-pointer"
                />
              </div>
            </div>
            
            <div className="mt-3 text-xs text-gray-500">
              Use the slider to navigate through slices, or use the play button to automatically cycle through the series.
            </div>
          </div>
        )}
        
        {/* View plane selector (Axial, Sagittal, Coronal) */}
        <div className="mt-4 flex justify-center">
          <div className="inline-flex rounded-md shadow-sm" role="group">
            <button
              type="button"
              className={`px-4 py-2 text-xs font-medium ${
                viewPlane === 'axial' 
                  ? 'bg-blue-600 text-white'
                  : 'bg-white text-gray-700 hover:bg-gray-50'
              } border border-gray-200 rounded-l-lg`}
            >
              Axial
            </button>
            <button
              type="button"
              className={`px-4 py-2 text-xs font-medium ${
                viewPlane === 'sagittal'
                  ? 'bg-blue-600 text-white'
                  : 'bg-white text-gray-700 hover:bg-gray-50'
              } border-t border-b border-gray-200`}
            >
              Sagittal
            </button>
            <button
              type="button"
              className={`px-4 py-2 text-xs font-medium ${
                viewPlane === 'coronal'
                  ? 'bg-blue-600 text-white'
                  : 'bg-white text-gray-700 hover:bg-gray-50'
              } border border-gray-200 rounded-r-lg`}
            >
              Coronal
            </button>
          </div>
        </div>
      </div>
    </div>
  );
};

MultiSliceViewer.propTypes = {
  slices: PropTypes.arrayOf(
    PropTypes.oneOfType([
      PropTypes.string,  // URL or data URL 
      PropTypes.shape({
        imageUrl: PropTypes.string,
        index: PropTypes.number
      })
    ])
  ).isRequired,
  findings: PropTypes.arrayOf(
    PropTypes.shape({
      type: PropTypes.string.isRequired,
      coordinates: PropTypes.arrayOf(PropTypes.number),
      sliceIndex: PropTypes.number,
      confidence: PropTypes.number,
      severity: PropTypes.oneOf(['low', 'medium', 'high'])
    })
  ),
  scanType: PropTypes.oneOf(['brain', 'lung', 'chest']),
  viewPlane: PropTypes.oneOf(['axial', 'sagittal', 'coronal'])
};

export default MultiSliceViewer;
