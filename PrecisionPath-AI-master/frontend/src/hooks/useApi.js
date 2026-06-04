import { useCallback } from 'react';
import { useNavigate } from 'react-router-dom';

export const useApi = () => {
  const navigate = useNavigate();
  
  const getToken = useCallback(() => {
    const storedUser = localStorage.getItem('user');
    return storedUser ? JSON.parse(storedUser).token : null;
  }, []);
  
  const handleResponse = useCallback(async (response) => {
    if (response.status === 401) {
      // Unauthorized - clear user data and redirect to login
      localStorage.removeItem('user');
      localStorage.removeItem('token');
      navigate('/login');
      throw new Error('Session expired. Please log in again.');
    }
    
    if (!response.ok) {
      // Try to parse error message from response
      let errorMessage = 'An error occurred';
      try {
        const errorData = await response.json();
        errorMessage = errorData.detail || errorData.message || errorMessage;
      } catch (e) {
        // If can't parse JSON, use status text
        errorMessage = response.statusText;
      }
      throw new Error(errorMessage);
    }
    
    return response.json();
  }, [navigate]);
  
  const get = useCallback(async (url) => {
    const token = getToken();
    
    const response = await fetch(url, {
      method: 'GET',
      headers: {
        'Content-Type': 'application/json',
        ...(token ? { 'Authorization': `Bearer ${token}` } : {}),
      },
    });
    
    return handleResponse(response);
  }, [getToken, handleResponse]);
  
  const post = useCallback(async (url, data) => {
    const token = getToken();
    
    const response = await fetch(url, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        ...(token ? { 'Authorization': `Bearer ${token}` } : {}),
      },
      body: JSON.stringify(data),
    });
    
    return handleResponse(response);
  }, [getToken, handleResponse]);
  
  const put = useCallback(async (url, data) => {
    const token = getToken();
    
    const response = await fetch(url, {
      method: 'PUT',
      headers: {
        'Content-Type': 'application/json',
        ...(token ? { 'Authorization': `Bearer ${token}` } : {}),
      },
      body: JSON.stringify(data),
    });
    
    return handleResponse(response);
  }, [getToken, handleResponse]);
  
  const del = useCallback(async (url) => {
    const token = getToken();
    
    const response = await fetch(url, {
      method: 'DELETE',
      headers: {
        'Content-Type': 'application/json',
        ...(token ? { 'Authorization': `Bearer ${token}` } : {}),
      },
    });
    
    return handleResponse(response);
  }, [getToken, handleResponse]);
  
  const uploadFile = useCallback(async (url, formData) => {
    const token = getToken();
    
    const response = await fetch(url, {
      method: 'POST',
      headers: {
        ...(token ? { 'Authorization': `Bearer ${token}` } : {}),
      },
      body: formData,
    });
    
    return handleResponse(response);
  }, [getToken, handleResponse]);
  
  return {
    get,
    post,
    put,
    del,
    uploadFile,
  };
};

export default useApi;