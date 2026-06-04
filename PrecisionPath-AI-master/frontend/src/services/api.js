// API configuration and base URL settings
const API_BASE_URL = process.env.REACT_APP_API_URL || 'http://localhost:8000';

// Helper function to get the auth token
const getToken = () => {
  const storedUser = localStorage.getItem('user');
  return storedUser ? JSON.parse(storedUser).token : null;
};

// Standard request headers
const getHeaders = (contentType = 'application/json') => {
  const token = getToken();
  return {
    'Content-Type': contentType,
    ...(token ? { Authorization: `Bearer ${token}` } : {})
  };
};

// Base API request function
const apiRequest = async (endpoint, options = {}, onProgress = null) => {
  const url = `${API_BASE_URL}${endpoint}`;
  
  // For upload progress monitoring
  if (onProgress && options.body instanceof FormData) {
    return new Promise((resolve, reject) => {
      const xhr = new XMLHttpRequest();
      xhr.open(options.method, url);
      
      // Set headers
      if (options.headers) {
        Object.keys(options.headers).forEach(header => {
          xhr.setRequestHeader(header, options.headers[header]);
        });
      }
      
      // Handle response
      xhr.onload = () => {
        if (xhr.status >= 200 && xhr.status < 300) {
          try {
            const data = JSON.parse(xhr.responseText);
            resolve(data);
          } catch (e) {
            resolve(xhr.responseText);
          }
        } else if (xhr.status === 401) {
          localStorage.removeItem('user');
          localStorage.removeItem('token');
          window.location.href = '/login';
          reject(new Error('Your session has expired. Please log in again.'));
        } else {
          let errorMessage = 'An error occurred';
          try {
            const errorData = JSON.parse(xhr.responseText);
            errorMessage = errorData.detail || errorData.message || errorMessage;
          } catch (e) {
            errorMessage = xhr.statusText;
          }
          reject(new Error(errorMessage));
        }
      };
      
      // Handle upload progress
      xhr.upload.onprogress = (event) => {
        if (event.lengthComputable && onProgress) {
          const progress = Math.round((event.loaded / event.total) * 100);
          onProgress(progress);
        }
      };
      
      // Handle errors
      xhr.onerror = () => reject(new Error('Network error occurred'));
      
      // Send request
      xhr.send(options.body);
    });
  }
  
  // Standard fetch for regular requests
  const response = await fetch(url, options);
  
  if (response.status === 401) {
    // Handle unauthorized
    localStorage.removeItem('user');
    localStorage.removeItem('token');
    window.location.href = '/login';
    throw new Error('Your session has expired. Please log in again.');
  }
  
  if (!response.ok) {
    let errorMessage = 'An error occurred';
    try {
      const errorData = await response.json();
      errorMessage = errorData.detail || errorData.message || errorMessage;
    } catch (e) {
      errorMessage = response.statusText;
    }
    throw new Error(errorMessage);
  }
  
  return response.json();
};

export const api = {
  get: (endpoint) => {
    return apiRequest(endpoint, {
      method: 'GET',
      headers: getHeaders()
    });
  },
  
  post: (endpoint, data) => {
    return apiRequest(endpoint, {
      method: 'POST',
      headers: getHeaders(),
      body: JSON.stringify(data)
    });
  },
  
  put: (endpoint, data) => {
    return apiRequest(endpoint, {
      method: 'PUT',
      headers: getHeaders(),
      body: JSON.stringify(data)
    });
  },
  
  delete: (endpoint) => {
    return apiRequest(endpoint, {
      method: 'DELETE',
      headers: getHeaders()
    });
  },
  
  upload: (endpoint, formData) => {
    return apiRequest(endpoint, {
      method: 'POST',
      headers: {
        Authorization: `Bearer ${getToken()}`
      },
      body: formData
    });
  }
};