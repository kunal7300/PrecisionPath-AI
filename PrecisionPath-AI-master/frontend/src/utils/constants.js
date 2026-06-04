// API Configuration
export const API_BASE_URL = process.env.REACT_APP_API_URL || 'http://localhost:8000';

// Authentication
export const TOKEN_KEY = 'token';
export const USER_KEY = 'user';
export const TOKEN_EXPIRY = 24 * 60 * 60 * 1000; // 24 hours in milliseconds

// Roles
export const ROLES = {
  ADMIN: 'admin',
  USER: 'user',
};

// Routes
export const ROUTES = {
  HOME: '/',
  LOGIN: '/login',
  DASHBOARD: '/dashboard',
  UPLOAD: '/upload',
  SCAN: '/scan/:scanId',
  HISTORY: '/history',
  ADMIN_DASHBOARD: '/admin',
  ADMIN_USERS: '/admin/users',
  HELP: '/help',
  CONTACT: '/contact',
};

// Scan Types
export const SCAN_TYPES = [
  { value: 'lung', label: 'Lung CT Scan' },
  { value: 'brain', label: 'Brain MRI' },
  { value: 'chest', label: 'Chest X-Ray' },
];

// Scan Status
export const SCAN_STATUS = {
  PENDING: 'pending',
  PROCESSING: 'processing',
  COMPLETED: 'completed',
  ERROR: 'error',
};

// Finding Severity
export const FINDING_SEVERITY = {
  LOW: 'low',
  MEDIUM: 'medium',
  HIGH: 'high',
};

// File Upload
export const MAX_FILE_SIZE = 100 * 1024 * 1024; // 100MB
export const ACCEPTED_FILE_FORMATS = [
  '.dcm',     // DICOM
  '.nii',     // NIfTI
  '.nii.gz',  // Compressed NIfTI
  '.png',     // PNG
  '.jpg',     // JPEG
  '.jpeg',    // JPEG
  '.tiff',    // TIFF
  '.dicom',   // DICOM
  '.ima',     // DICOM
];

// Pagination
export const DEFAULT_PAGE_SIZE = 10;