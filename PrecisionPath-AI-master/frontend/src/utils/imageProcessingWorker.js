/**
 * Web Worker for image processing tasks
 * This allows heavy image processing to run in a separate thread
 */

// Histogram equalization worker implementation
const histogramEqualization = (imageData, alpha = 1.0) => {
  // Extract image data
  const canvas = new OffscreenCanvas(imageData.width, imageData.height);
  const ctx = canvas.getContext('2d');
  
  // Load image data
  const img = new Image();
  img.src = imageData;
  
  return new Promise((resolve) => {
    img.onload = () => {
      // Set canvas dimensions
      canvas.width = img.width;
      canvas.height = img.height;
      
      // Draw the image
      ctx.drawImage(img, 0, 0);
      
      // Get pixel data
      const imageData = ctx.getImageData(0, 0, canvas.width, canvas.height);
      const data = imageData.data;
      const len = data.length;
      
      // Calculate histograms for each channel (optimized for speed)
      const histR = new Uint32Array(256).fill(0);
      const histG = new Uint32Array(256).fill(0);
      const histB = new Uint32Array(256).fill(0);
      
      // Use typed arrays and efficient loops for better performance
      for (let i = 0; i < len; i += 4) {
        histR[data[i]]++;
        histG[data[i + 1]]++;
        histB[data[i + 2]]++;
      }
      
      // Calculate cumulative distribution function (CDF)
      const cdfR = new Uint32Array(256);
      const cdfG = new Uint32Array(256);
      const cdfB = new Uint32Array(256);
      
      cdfR[0] = histR[0];
      cdfG[0] = histG[0];
      cdfB[0] = histB[0];
      
      for (let i = 1; i < 256; i++) {
        cdfR[i] = cdfR[i - 1] + histR[i];
        cdfG[i] = cdfG[i - 1] + histG[i];
        cdfB[i] = cdfB[i - 1] + histB[i];
      }
      
      // Normalize the CDF
      const totalPixels = (canvas.width * canvas.height);
      const lookupR = new Uint8Array(256);
      const lookupG = new Uint8Array(256);
      const lookupB = new Uint8Array(256);
      
      for (let i = 0; i < 256; i++) {
        // Apply alpha blending for adjustable intensity
        lookupR[i] = Math.round((cdfR[i] / totalPixels) * 255 * alpha + i * (1 - alpha));
        lookupG[i] = Math.round((cdfG[i] / totalPixels) * 255 * alpha + i * (1 - alpha));
        lookupB[i] = Math.round((cdfB[i] / totalPixels) * 255 * alpha + i * (1 - alpha));
      }
      
      // Apply the transformation
      for (let i = 0; i < len; i += 4) {
        data[i] = lookupR[data[i]];
        data[i + 1] = lookupG[data[i + 1]];
        data[i + 2] = lookupB[data[i + 2]];
      }
      
      // Put the modified data back
      ctx.putImageData(imageData, 0, 0);
      
      // Return the result as a data URL
      resolve(canvas.convertToBlob().then(blob => {
        return URL.createObjectURL(blob);
      }));
    };
    
    img.onerror = () => {
      resolve({ error: 'Failed to load image' });
    };
  });
};

// Apply windowing worker implementation
const applyWindowing = (imageData, windowCenter, windowWidth) => {
  // Similar implementation but optimized for worker
  // ...implementation details
};

// Handle messages from the main thread
self.onmessage = async (e) => {
  const { operation, input, ...params } = e.data;
  
  try {
    let result;
    
    switch (operation) {
      case 'histogramEqualization':
        result = await histogramEqualization(input, params.alpha);
        break;
      case 'applyWindowing':
        result = await applyWindowing(input, params.windowCenter, params.windowWidth);
        break;
      default:
        throw new Error(`Unknown operation: ${operation}`);
    }
    
    self.postMessage({ result });
  } catch (error) {
    self.postMessage({ error: error.message });
  }
};
