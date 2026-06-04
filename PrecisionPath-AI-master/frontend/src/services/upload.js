import { api } from './api';

export const uploadService = {
  // Upload a medical scan
  uploadScan: async (files, patientId, scanType) => {
    const formData = new FormData();
    
    // Add files to form data
    if (Array.isArray(files)) {
      files.forEach(file => {
        formData.append('files', file);
      });
    } else {
      formData.append('files', files);
    }
    
    // Add metadata
    formData.append('patientId', patientId);
    formData.append('scanType', scanType);
    
    return api.upload('/api/v1/scans/upload', formData);
  },
  
  // Get list of accepted file formats
  getAcceptedFileFormats: () => {
    return [
      '.dcm',     // DICOM
      '.nii',     // NIfTI
      '.nii.gz',  // Compressed NIfTI
      '.png',     // PNG
      '.jpg',     // JPEG
      '.jpeg',    // JPEG
      '.tiff',    // TIFF
      '.dicom',   // DICOM
      '.ima',     // DICOM
      '.mnc',     // MINC
      '.mgh',     // FreeSurfer
      '.mgz',     // FreeSurfer (compressed)
    ];
  },
  
  // Validate files before upload
  validateFiles: (files) => {
    const acceptedFormats = uploadService.getAcceptedFileFormats();
    const maxFileSize = 100 * 1024 * 1024; // 100MB
    const errors = [];
    
    Array.from(files).forEach(file => {
      // Check file size
      if (file.size > maxFileSize) {
        errors.push(`File "${file.name}" exceeds the maximum allowed size of 100MB`);
      }
      
      // Check file type
      const fileName = file.name.toLowerCase();
      const isValidFormat = acceptedFormats.some(format => fileName.endsWith(format));
      
      if (!isValidFormat) {
        errors.push(`File "${file.name}" is not an accepted medical image format`);
      }
    });
    
    return {
      isValid: errors.length === 0,
      errors
    };
  },
  
  // Check scan upload status
  checkScanStatus: async (scanId) => {
    return api.get(`/api/v1/scans/${scanId}/status`);
  }
};

export default uploadService;