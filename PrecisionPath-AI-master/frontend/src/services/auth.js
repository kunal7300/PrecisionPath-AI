import { api } from './api';

export const authService = {
  // Log in user
  login: async (email, password) => {
    try {
      const response = await api.post('/api/v1/auth/login', { email, password });
      
      // Store user data and token in local storage
      localStorage.setItem('user', JSON.stringify({
        id: response.user.id,
        firstName: response.user.firstName,
        lastName: response.user.lastName,
        email: response.user.email,
        role: response.user.role,
        token: response.token
      }));
      localStorage.setItem('token', response.token);
      
      return response;
    } catch (error) {
      throw error;
    }
  },
  
  // Log out user
  logout: () => {
    localStorage.removeItem('user');
    localStorage.removeItem('token');
  },
  
  // Get current authenticated user
  getCurrentUser: () => {
    const user = localStorage.getItem('user');
    return user ? JSON.parse(user) : null;
  },
  
  // Verify if token is still valid
  verifyToken: async () => {
    try {
      return await api.get('/api/v1/auth/verify-token');
    } catch (error) {
      // Token is invalid, clear storage
      localStorage.removeItem('user');
      localStorage.removeItem('token');
      throw error;
    }
  },
  
  // Reset password request
  requestPasswordReset: async (email) => {
    return api.post('/api/v1/auth/reset-password-request', { email });
  },
  
  // Reset password with token
  resetPassword: async (token, newPassword) => {
    return api.post('/api/v1/auth/reset-password', { token, newPassword });
  },
  
  // Update user profile
  updateProfile: async (userId, userData) => {
    return api.put(`/api/v1/users/${userId}`, userData);
  },
  
  // Change password
  changePassword: async (userId, currentPassword, newPassword) => {
    return api.post(`/api/v1/users/${userId}/change-password`, {
      currentPassword,
      newPassword
    });
  },
  
  // Check if user is authenticated
  isAuthenticated: () => {
    const user = authService.getCurrentUser();
    return !!user;
  },
  
  // Check if user has specific role
  hasRole: (requiredRole) => {
    const user = authService.getCurrentUser();
    return user && user.role === requiredRole;
  }
};