/**
 * Utility functions for handling medical image visualization
 */

/**
 * Convert a visualization array (e.g., numpy array) to a data URL
 * @param {Array|Uint8Array} visualizationData - The raw visualization data
 * @param {number} width - Image width
 * @param {number} height - Image height
 * @param {string} format - Format of the data (e.g., 'rgb', 'rgba', 'heatmap')
 * @returns {string} Data URL for the visualization
 */
export const convertVisualizationToDataURL = (visualizationData, width, height, format = 'rgb') => {
  // If it's already a data URL (string starting with 'data:'), return as is
  if (typeof visualizationData === 'string' && visualizationData.startsWith('data:')) {
    return visualizationData;
  }

  const canvas = document.createElement('canvas');
  canvas.width = width;
  canvas.height = height;
  const ctx = canvas.getContext('2d');
  
  // Create ImageData from the array
  const imageData = ctx.createImageData(width, height);
  
  if (format === 'rgb') {
    // RGB format (3 channels)
    for (let i = 0; i < visualizationData.length; i += 3) {
      const pixelIndex = i / 3 * 4;
      imageData.data[pixelIndex] = visualizationData[i]; // R
      imageData.data[pixelIndex + 1] = visualizationData[i + 1]; // G
      imageData.data[pixelIndex + 2] = visualizationData[i + 2]; // B
      imageData.data[pixelIndex + 3] = 255; // Alpha (fully opaque)
    }
  } else if (format === 'rgba') {
    // RGBA format (4 channels)
    for (let i = 0; i < visualizationData.length; i++) {
      imageData.data[i] = visualizationData[i];
    }
  } else if (format === 'heatmap') {
    // Heatmap (single channel, convert to a color map)
    for (let i = 0; i < visualizationData.length; i++) {
      const value = visualizationData[i];
      const pixelIndex = i * 4;
      
      // Simple heatmap: blue (cold) to red (hot)
      if (value < 0.25) {
        // Blue to cyan
        const t = value / 0.25;
        imageData.data[pixelIndex] = 0; // R
        imageData.data[pixelIndex + 1] = Math.floor(255 * t); // G
        imageData.data[pixelIndex + 2] = 255; // B
      } else if (value < 0.5) {
        // Cyan to green
        const t = (value - 0.25) / 0.25;
        imageData.data[pixelIndex] = 0; // R
        imageData.data[pixelIndex + 1] = 255; // G
        imageData.data[pixelIndex + 2] = Math.floor(255 * (1 - t)); // B
      } else if (value < 0.75) {
        // Green to yellow
        const t = (value - 0.5) / 0.25;
        imageData.data[pixelIndex] = Math.floor(255 * t); // R
        imageData.data[pixelIndex + 1] = 255; // G
        imageData.data[pixelIndex + 2] = 0; // B
      } else {
        // Yellow to red
        const t = (value - 0.75) / 0.25;
        imageData.data[pixelIndex] = 255; // R
        imageData.data[pixelIndex + 1] = Math.floor(255 * (1 - t)); // G
        imageData.data[pixelIndex + 2] = 0; // B
      }
      
      // Set alpha based on value
      imageData.data[pixelIndex + 3] = value > 0.1 ? 200 : 0;
    }
  }
  
  // Put the image data on the canvas and convert to data URL
  ctx.putImageData(imageData, 0, 0);
  return canvas.toDataURL('image/png');
};

/**
 * Convert base64 response from backend to data URL
 * @param {string} base64Data - Base64 encoded image data
 * @param {string} mimeType - MIME type of the image
 * @returns {string} Data URL
 */
export const base64ToDataURL = (base64Data, mimeType = 'image/png') => {
  return `data:${mimeType};base64,${base64Data}`;
};

/**
 * Merge original medical scan with AI visualization overlay
 * @param {string} originalImageUrl - URL or data URL of original scan
 * @param {string} visualizationUrl - URL or data URL of visualization
 * @param {number} opacity - Opacity of visualization layer (0-1)
 * @returns {Promise<string>} Data URL of merged image
 */
export const mergeImages = async (originalImageUrl, visualizationUrl, opacity = 0.7) => {
  return new Promise((resolve, reject) => {
    const originalImg = new Image();
    const visImg = new Image();
    let loadedCount = 0;
    
    const checkBothLoaded = () => {
      loadedCount++;
      if (loadedCount === 2) {
        try {
          const canvas = document.createElement('canvas');
          canvas.width = originalImg.width;
          canvas.height = originalImg.height;
          const ctx = canvas.getContext('2d');
          
          // Draw original image
          ctx.drawImage(originalImg, 0, 0);
          
          // Draw visualization with opacity
          ctx.globalAlpha = opacity;
          ctx.drawImage(visImg, 0, 0, originalImg.width, originalImg.height);
          ctx.globalAlpha = 1.0;
          
          resolve(canvas.toDataURL('image/png'));
        } catch (error) {
          reject(error);
        }
      }
    };
    
    originalImg.onload = checkBothLoaded;
    visImg.onload = checkBothLoaded;
    originalImg.onerror = () => reject(new Error('Failed to load original image'));
    visImg.onerror = () => reject(new Error('Failed to load visualization image'));
    
    originalImg.src = originalImageUrl;
    visImg.src = visualizationUrl;
  });
};

/**
 * Convert binary DICOM data to displayable image
 * Uses dicom-parser and cornerstone libraries for proper DICOM handling
 * @param {ArrayBuffer} dicomData - Raw DICOM data 
 * @returns {Promise<string>} Data URL of DICOM image
 */
export const convertDicomToImage = async (dicomData) => {
  try {
    // Import libraries dynamically to avoid loading them unless needed
    const dicomParser = await import('dicom-parser');
    const cornerstone = await import('cornerstone-core');

    // Parse the DICOM data
    const byteArray = new Uint8Array(dicomData);
    const dataSet = dicomParser.parseDicom(byteArray);
    
    // Extract image properties
    const width = dataSet.uint16('x00280010'); // Rows
    const height = dataSet.uint16('x00280011'); // Columns
    const bitsAllocated = dataSet.uint16('x00280100');
    const bitsStored = dataSet.uint16('x00280101');
    const highBit = dataSet.uint16('x00280102');
    const pixelRepresentation = dataSet.uint16('x00280103');
    const samplesPerPixel = dataSet.uint16('x00280002') || 1;
    const photometricInterpretation = dataSet.string('x00280004') || '';
    
    // Get pixel data from the dataset
    const pixelDataElement = dataSet.elements.x7fe00010;
    const pixelData = new Uint8Array(
      dicomData, 
      pixelDataElement.dataOffset,
      pixelDataElement.length
    );
    
    // Create cornerstone image object
    const image = {
      imageId: 'dicomImage',
      minPixelValue: 0,
      maxPixelValue: Math.pow(2, bitsStored) - 1,
      slope: dataSet.floatString('x00281053') || 1,
      intercept: dataSet.floatString('x00281052') || 0,
      windowCenter: dataSet.floatString('x00281050') || undefined,
      windowWidth: dataSet.floatString('x00281051') || undefined,
      rows: height,
      columns: width,
      height: height,
      width: width,
      color: photometricInterpretation === 'RGB' || samplesPerPixel === 3,
      columnPixelSpacing: dataSet.floatString('x00280030') || 1,
      rowPixelSpacing: dataSet.floatString('x00280030', 1) || 1,
      sizeInBytes: pixelData.length,
      getPixelData: () => pixelData
    };
    
    // Create a canvas to render the image
    const canvas = document.createElement('canvas');
    canvas.width = width;
    canvas.height = height;
    const ctx = canvas.getContext('2d');
    
    // Use Cornerstone to render the image
    await cornerstone.enable(canvas);
    await cornerstone.displayImage(canvas, image);
    
    // Get the data URL
    const dataUrl = canvas.toDataURL('image/png');
    
    // Clean up
    cornerstone.disable(canvas);
    
    return dataUrl;
  } catch (error) {
    console.error('Error converting DICOM to image:', error);
    
    // Return a meaningful error image instead of just failing
    const canvas = document.createElement('canvas');
    canvas.width = 512;
    canvas.height = 512;
    const ctx = canvas.getContext('2d');
    
    // Create an error image
    ctx.fillStyle = 'black';
    ctx.fillRect(0, 0, canvas.width, canvas.height);
    ctx.fillStyle = 'red';
    ctx.font = '20px Arial';
    ctx.textAlign = 'center';
    ctx.fillText('Error loading DICOM image', canvas.width/2, canvas.height/2 - 20);
    ctx.fillText('Check console for details', canvas.width/2, canvas.height/2 + 20);
    
    return canvas.toDataURL('image/png');
  }
};

export default {
  convertVisualizationToDataURL,
  base64ToDataURL,
  mergeImages,
  convertDicomToImage
};
