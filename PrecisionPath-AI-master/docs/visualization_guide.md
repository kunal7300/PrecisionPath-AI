# Visualization Components Guide - PrecisionPath AI

This guide explains the visualization components available in PrecisionPath AI for displaying medical imaging results.

## Overview

PrecisionPath AI provides several types of visualization components to allow medical professionals to interact with imaging data and AI findings:

1. **Basic 2D Visualization**
2. **Multi-Slice Visualization**
3. **3D Volumetric Visualization**
4. **Image Enhancement Tools**

## Component Types

### 1. MedicalScanViewer (2D)

The `MedicalScanViewer` component provides interactive 2D visualization of medical images with AI-generated overlays.

#### Features

- Display original scan with AI findings overlay
- Adjustable overlay opacity
- Pan and zoom capabilities
- Interactive findings highlighting
- Image enhancement tools

#### Usage

```jsx
import MedicalScanViewer from '../components/visualization/MedicalScanViewer';

// In your component
<MedicalScanViewer 
  originalImage="path/to/image.png"
  visualizationData="path/to/heatmap.png"
  findings={[
    {
      type: "Lung Nodule",
      coordinates: [256, 128],
      confidence: 85,
      severity: "medium",
      description: "Potential lung nodule detected"
    }
  ]}
  scanType="lung"
/>
```

#### Image Enhancement Options

The 2D viewer includes several image enhancement options:

1. **Histogram Equalization**: Enhances image contrast
2. **Window/Level Adjustment**: Controls brightness and contrast with medical precision
3. **Edge Detection**: Highlights structural boundaries

### 2. MultiSliceViewer

The `MultiSliceViewer` component allows for navigation through a series of image slices, essential for CT and MRI series.

#### Features

- Slice-by-slice navigation
- Automatic playback of slices
- Findings visualization across slices
- Brightness/contrast controls
- Multiple view planes (axial, sagittal, coronal)

#### Usage

```jsx
import MultiSliceViewer from '../components/visualization/MultiSliceViewer';

// In your component
<MultiSliceViewer 
  slices={[
    "path/to/slice1.png",
    "path/to/slice2.png",
    // ... more slices
  ]}
  findings={findings}
  scanType="brain"
  viewPlane="axial"
/>
```

### 3. Medical3DViewer

The `Medical3DViewer` component provides 3D visualization of volumetric medical data using Three.js.

#### Features

- Interactive 3D rendering
- Rotation, zoom, and pan controls
- Adjustable rendering quality
- Findings visualization in 3D space
- Volumetric data exploration

#### Usage

```jsx
import Medical3DViewer from '../components/visualization/Medical3DViewer';

// In your component
<Medical3DViewer 
  volumeData={volumetricData}
  dimensions={{width: 256, height: 256, depth: 128}}
  findings={findings}
  colorMap="viridis"
  threshold={0.5}
/>
```

## Image Processing Utilities

The following utilities are available in `utils/imageProcessing.js` for enhancing medical images:

### Histogram Equalization

```javascript
import { histogramEqualization } from '../utils/imageProcessing';

// Apply histogram equalization to an image
const enhancedImage = await histogramEqualization(originalImage, 0.8);
```

### Window/Level Adjustment

```javascript
import { applyWindowing } from '../utils/imageProcessing';

// Apply windowing to optimize tissue visibility
const windowedImage = await applyWindowing(
  originalImage, 
  127, // window center (brightness)
  200  // window width (contrast)
);
```

### Edge Detection

```javascript
import { edgeDetection } from '../utils/imageProcessing';

// Apply edge detection to highlight structures
const edgeImage = await edgeDetection(
  originalImage,
  20,   // threshold 
  true  // overlay on original
);
```

## Visualization Data Format

### 2D Visualization

AI model outputs should include:

- **findings**: Array of detected anomalies with coordinates, confidence, and severity
- **visualization**: Base64-encoded overlay image or heatmap

Example:
```json
{
  "findings": [
    {
      "type": "Brain Tumor",
      "coordinates": [128, 128],
      "confidence": 92.5,
      "severity": "high",
      "description": "Potential glioblastoma detected"
    }
  ],
  "visualization": "base64-encoded-image-data",
  "visualizationUrl": "url-to-visualization-image"
}
```

### 3D Visualization

For 3D visualization, include additional:

- **volumeData**: Volumetric representation or reference
- **dimensions**: Width, height, and depth of the volume
- **slices**: Array of image slices for multi-slice view

For each finding, include 3D coordinates:

```json
{
  "findings": [
    {
      "type": "Lung Nodule",
      "coordinates": [128, 128],
      "coordinates3D": [0.2, 0.5, -0.3],
      "confidence": 85,
      "severity": "medium"
    }
  ]
}
```

## Best Practices

1. **Performance**: Use lazy loading for visualization components
2. **Memory Management**: Clean up WebGL contexts and large image data when components unmount
3. **Accessibility**: Provide keyboard navigation for all interactive components
4. **Responsiveness**: Ensure visualizations work well on different screen sizes
5. **Browser Compatibility**: Test on major browsers; WebGL features may require fallbacks

## Integration with ML Models

The visualization components expect specific data formats from the ML models. When developing new ML models:

1. Ensure heatmap/segmentation outputs are properly scaled
2. Include severity assessments based on consistent criteria
3. Provide confidence scores for all findings
4. Generate proper visualization overlays matching the original image dimensions
5. Format 3D coordinates consistently for volumetric data

## Future Enhancements

Planned visualization enhancements include:

1. WebGL-based volume rendering for faster 3D visualization
2. Support for annotations and measurements
3. Comparative visualization for before/after analysis
4. Automatic registration and fusion of multi-modal images
5. Enhanced reporting with annotated screenshots
