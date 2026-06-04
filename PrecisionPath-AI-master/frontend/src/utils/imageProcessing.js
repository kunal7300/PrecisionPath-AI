/**
 * Utility functions for medical image processing
 * Optimized for large datasets and performance
 */

// Use a worker pool for parallel image processing when available
let workerPool = [];
const MAX_WORKERS = navigator.hardwareConcurrency || 4;

// Initialize worker pool
const initWorkerPool = () => {
  if (workerPool.length === 0 && typeof Worker !== 'undefined') {
    for (let i = 0; i < MAX_WORKERS; i++) {
      const worker = new Worker(new URL('./imageProcessingWorker.js', import.meta.url), { type: 'module' });
      worker.busy = false;
      workerPool.push(worker);
    }
  }
};

// Get available worker from pool
const getWorker = () => {
  initWorkerPool();
  return workerPool.find(worker => !worker.busy) || null;
};

/**
 * Apply histogram equalization to an image to enhance contrast
 * Uses web workers for parallel processing when available
 * 
 * @param {HTMLImageElement|HTMLCanvasElement|string} input - Input image element, canvas, or data URL
 * @param {number} alpha - Intensity of equalization (0-1)
 * @returns {Promise<string>} Data URL of the equalized image
 */
export const histogramEqualization = async (input, alpha = 1.0) => {
  // Try to use web worker for parallelization
  const worker = getWorker();
  
  if (worker) {
    return new Promise((resolve, reject) => {
      worker.busy = true;
      
      worker.onmessage = (e) => {
        worker.busy = false;
        if (e.data.error) {
          reject(new Error(e.data.error));
        } else {
          resolve(e.data.result);
        }
      };
      
      // Convert input to data URL if it's not already
      if (typeof input !== 'string') {
        const canvas = document.createElement('canvas');
        const ctx = canvas.getContext('2d');
        canvas.width = input.width || input.naturalWidth;
        canvas.height = input.height || input.naturalHeight;
        ctx.drawImage(input, 0, 0);
        input = canvas.toDataURL('image/png');
      }
      
      worker.postMessage({ 
        operation: 'histogramEqualization', 
        input, 
        alpha 
      });
    });
  }
  
  // Fallback to main thread processing
  return new Promise((resolve, reject) => {
    // Create canvas and context for processing
    const canvas = document.createElement('canvas');
    const ctx = canvas.getContext('2d', { willReadFrequently: true });
    
    // Function to process the image once loaded
    const processImage = (img) => {
      // Set canvas dimensions to match the image
      canvas.width = img.width;
      canvas.height = img.height;
      
      // Draw the original image onto the canvas
      ctx.drawImage(img, 0, 0);
      
      // Get the image data
      const imageData = ctx.getImageData(0, 0, canvas.width, canvas.height);
      const data = imageData.data;
      
      // Calculate histograms for each channel
      const histR = new Array(256).fill(0);
      const histG = new Array(256).fill(0);
      const histB = new Array(256).fill(0);
      
      // Count pixel values
      for (let i = 0; i < data.length; i += 4) {
        histR[data[i]]++;
        histG[data[i + 1]]++;
        histB[data[i + 2]]++;
      }
      
      // Calculate cumulative distribution functions (CDFs)
      const cdfR = new Array(256).fill(0);
      const cdfG = new Array(256).fill(0);
      const cdfB = new Array(256).fill(0);
      
      cdfR[0] = histR[0];
      cdfG[0] = histG[0];
      cdfB[0] = histB[0];
      
      for (let i = 1; i < 256; i++) {
        cdfR[i] = cdfR[i - 1] + histR[i];
        cdfG[i] = cdfG[i - 1] + histG[i];
        cdfB[i] = cdfB[i - 1] + histB[i];
      }
      
      // Normalize CDFs
      const numPixels = canvas.width * canvas.height;
      for (let i = 0; i < 256; i++) {
        cdfR[i] = Math.round((cdfR[i] / numPixels) * 255);
        cdfG[i] = Math.round((cdfG[i] / numPixels) * 255);
        cdfB[i] = Math.round((cdfB[i] / numPixels) * 255);
      }
      
      // Apply histogram equalization
      for (let i = 0; i < data.length; i += 4) {
        // Blend original with equalized based on alpha
        data[i] = (1 - alpha) * data[i] + alpha * cdfR[data[i]];
        data[i + 1] = (1 - alpha) * data[i + 1] + alpha * cdfG[data[i + 1]];
        data[i + 2] = (1 - alpha) * data[i + 2] + alpha * cdfB[data[i + 2]];
      }
      
      // Put the modified pixels back
      ctx.putImageData(imageData, 0, 0);
      
      // Return the data URL
      resolve(canvas.toDataURL('image/png'));
    };
    
    // Handle different input types
    if (input instanceof HTMLImageElement && input.complete) {
      processImage(input);
    } else if (input instanceof HTMLCanvasElement) {
      const img = new Image();
      img.src = input.toDataURL();
      img.onload = () => processImage(img);
      img.onerror = () => reject(new Error('Failed to load canvas as image'));
    } else if (typeof input === 'string') {
      const img = new Image();
      img.src = input;
      img.onload = () => processImage(img);
      img.onerror = () => reject(new Error('Failed to load image from URL'));
    } else if (input instanceof HTMLImageElement) {
      // Image is not yet loaded
      input.onload = () => processImage(input);
      input.onerror = () => reject(new Error('Failed to load image'));
    } else {
      reject(new Error('Invalid input type for histogram equalization'));
    }
  });
};

/**
 * Apply windowing (brightness/contrast adjustment) to a medical image
 * Common in radiology to highlight specific tissues
 * 
 * @param {HTMLImageElement|HTMLCanvasElement|string} input - Input image element, canvas, or data URL
 * @param {number} windowCenter - Window center (brightness)
 * @param {number} windowWidth - Window width (contrast)
 * @returns {Promise<string>} Data URL of the windowed image
 */
export const applyWindowing = async (input, windowCenter = 127, windowWidth = 255) => {
  return new Promise((resolve, reject) => {
    const canvas = document.createElement('canvas');
    const ctx = canvas.getContext('2d');
    
    const processImage = (img) => {
      canvas.width = img.width;
      canvas.height = img.height;
      
      ctx.drawImage(img, 0, 0);
      
      const imageData = ctx.getImageData(0, 0, canvas.width, canvas.height);
      const data = imageData.data;
      
      // Calculate windowing parameters
      const ymin = Math.max(0, windowCenter - windowWidth / 2);
      const ymax = Math.min(255, windowCenter + windowWidth / 2);
      
      // Apply windowing transformation
      for (let i = 0; i < data.length; i += 4) {
        // Apply to all RGB channels
        for (let j = 0; j < 3; j++) {
          const pixelValue = data[i + j];
          
          // Linear transformation
          if (pixelValue <= ymin) {
            data[i + j] = 0;
          } else if (pixelValue >= ymax) {
            data[i + j] = 255;
          } else {
            data[i + j] = ((pixelValue - ymin) / (ymax - ymin)) * 255;
          }
        }
      }
      
      ctx.putImageData(imageData, 0, 0);
      resolve(canvas.toDataURL('image/png'));
    };
    
    // Handle different input types (same as histogramEqualization)
    if (input instanceof HTMLImageElement && input.complete) {
      processImage(input);
    } else if (input instanceof HTMLCanvasElement) {
      const img = new Image();
      img.src = input.toDataURL();
      img.onload = () => processImage(img);
      img.onerror = () => reject(new Error('Failed to load canvas as image'));
    } else if (typeof input === 'string') {
      const img = new Image();
      img.src = input;
      img.onload = () => processImage(img);
      img.onerror = () => reject(new Error('Failed to load image from URL'));
    } else if (input instanceof HTMLImageElement) {
      // Image is not yet loaded
      input.onload = () => processImage(input);
      input.onerror = () => reject(new Error('Failed to load image'));
    } else {
      reject(new Error('Invalid input type for windowing'));
    }
  });
};

/**
 * Apply edge detection to highlight structures in medical images
 * 
 * @param {HTMLImageElement|HTMLCanvasElement|string} input - Input image element, canvas, or data URL
 * @param {number} threshold - Edge detection threshold (0-255)
 * @param {boolean} overlay - If true, overlay edges on original image; if false, return edges only
 * @returns {Promise<string>} Data URL of the edge-detected image
 */
export const edgeDetection = async (input, threshold = 20, overlay = true) => {
  return new Promise((resolve, reject) => {
    const canvas = document.createElement('canvas');
    const ctx = canvas.getContext('2d');
    
    const processImage = (img) => {
      canvas.width = img.width;
      canvas.height = img.height;
      
      ctx.drawImage(img, 0, 0);
      
      const imageData = ctx.getImageData(0, 0, canvas.width, canvas.height);
      const origData = ctx.getImageData(0, 0, canvas.width, canvas.height);
      const data = imageData.data;
      const width = canvas.width;
      const height = canvas.height;
      
      // Create a new array for the edge image
      const edges = new Uint8ClampedArray(data.length);
      
      // Sobel kernels
      const sobelX = [-1, 0, 1, -2, 0, 2, -1, 0, 1];
      const sobelY = [-1, -2, -1, 0, 0, 0, 1, 2, 1];
      
      // Apply Sobel operator
      for (let y = 1; y < height - 1; y++) {
        for (let x = 1; x < width - 1; x++) {
          const pixelIndex = (y * width + x) * 4;
          
          // Convert to grayscale first
          const gray = (data[pixelIndex] + data[pixelIndex + 1] + data[pixelIndex + 2]) / 3;
          
          // Apply convolution
          let gx = 0;
          let gy = 0;
          
          for (let ky = -1; ky <= 1; ky++) {
            for (let kx = -1; kx <= 1; kx++) {
              const idx = ((y + ky) * width + (x + kx)) * 4;
              const grayValue = (data[idx] + data[idx + 1] + data[idx + 2]) / 3;
              
              gx += grayValue * sobelX[(ky + 1) * 3 + (kx + 1)];
              gy += grayValue * sobelY[(ky + 1) * 3 + (kx + 1)];
            }
          }
          
          // Calculate gradient magnitude
          const magnitude = Math.sqrt(gx * gx + gy * gy);
          
          // Apply threshold
          const edgeValue = magnitude > threshold ? 255 : 0;
          
          // Store edge value
          edges[pixelIndex] = edgeValue;
          edges[pixelIndex + 1] = edgeValue;
          edges[pixelIndex + 2] = edgeValue;
          edges[pixelIndex + 3] = 255;
        }
      }
      
      // Create the final image
      if (overlay) {
        // Overlay edges on original image
        for (let i = 0; i < data.length; i += 4) {
          if (edges[i] === 255) {
            // Edge detected, use edge color (green in this case)
            data[i] = 0;
            data[i + 1] = 255;
            data[i + 2] = 0;
          }
        }
      } else {
        // Use edges only
        for (let i = 0; i < data.length; i += 4) {
          data[i] = edges[i];
          data[i + 1] = edges[i + 1];
          data[i + 2] = edges[i + 2];
        }
      }
      
      ctx.putImageData(imageData, 0, 0);
      resolve(canvas.toDataURL('image/png'));
    };
    
    // Handle different input types (same as other functions)
    if (input instanceof HTMLImageElement && input.complete) {
      processImage(input);
    } else if (input instanceof HTMLCanvasElement) {
      const img = new Image();
      img.src = input.toDataURL();
      img.onload = () => processImage(img);
      img.onerror = () => reject(new Error('Failed to load canvas as image'));
    } else if (typeof input === 'string') {
      const img = new Image();
      img.src = input;
      img.onload = () => processImage(img);
      img.onerror = () => reject(new Error('Failed to load image from URL'));
    } else if (input instanceof HTMLImageElement) {
      // Image is not yet loaded
      input.onload = () => processImage(input);
      input.onerror = () => reject(new Error('Failed to load image'));
    } else {
      reject(new Error('Invalid input type for edge detection'));
    }
  });
};

export default {
  histogramEqualization,
  applyWindowing,
  edgeDetection
};
