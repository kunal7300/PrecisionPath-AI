import { useState, useEffect, useCallback } from 'react';

const useAuth = () => {
  const [user, setUser] = useState(null);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState(null);
  
  const checkAuthStatus = useCallback(async () => {
    try {
      setIsLoading(true);
      // Try to get the user from localStorage
      const storedUser = localStorage.getItem('user');
      
      if (storedUser) {
        // Verify the token is still valid
        const response = await fetch('/api/v1/auth/verify-token', {
          method: 'GET',
          headers: {
            'Authorization': `Bearer ${JSON.parse(storedUser).token}`,
          },
        });
        
        if (response.ok) {
          setUser(JSON.parse(storedUser));
        } else {
          // Token is invalid, clear storage
          localStorage.removeItem('user');
          localStorage.removeItem('token');
          setUser(null);
        }
      } else {
        setUser(null);
      }
    } catch (err) {
      console.error('Auth check error:', err);
      setError('Failed to verify authentication status');
      setUser(null);
    } finally {
      setIsLoading(false);
    }
  }, []);
  
  useEffect(() => {
    checkAuthStatus();
  }, [checkAuthStatus]);
  
  const login = async (email, password) => {
    try {
      setError(null);
      const response = await fetch('/api/v1/auth/login', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({ email, password }),
      });
      
      if (!response.ok) {
        throw new Error('Login failed');
      }
      
      const data = await response.json();
      
      // Store user info and token
      localStorage.setItem('user', JSON.stringify({
        id: data.user.id,
        firstName: data.user.firstName,
        lastName: data.user.lastName,
        email: data.user.email,
        role: data.user.role,
        token: data.token
      }));
      localStorage.setItem('token', data.token);
      
      setUser({
        id: data.user.id,
        firstName: data.user.firstName,
        lastName: data.user.lastName,
        email: data.user.email,
        role: data.user.role,
        token: data.token
      });
      
      return data;
    } catch (err) {
      console.error('Login error:', err);
      setError(err.message || 'Login failed');
      throw err;
    }
  };
  
  const logout = () => {
    localStorage.removeItem('user');
    localStorage.removeItem('token');
    setUser(null);
  };
  
  return {
    user,
    isLoading,
    error,
    login,
    logout,
  };
};

export default useAuth;
export { useAuth };