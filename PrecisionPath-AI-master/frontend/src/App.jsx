import React, { Suspense, lazy } from 'react';
import { BrowserRouter as Router, Routes, Route, Navigate } from 'react-router-dom';
import { useAuth } from './hooks/useAuth';

// Layouts
import Header from './components/common/Header';
import Sidebar from './components/common/Sidebar';

// Auth Components
import ProtectedRoute from './components/auth/ProtectedRoute';

// Common Components
import LoadingSpinner from './components/common/LoadingSpinner';

// Lazy-loaded components for better performance with large datasets
const LoginForm = lazy(() => import('./components/auth/LoginForm'));

// Dashboard Components - lazy loaded
const Dashboard = lazy(() => import('./components/dashboard/Dashboard'));
const ScanUpload = lazy(() => import('./components/dashboard/ScanUpload'));
const ScanResults = lazy(() => import('./components/dashboard/ScanResults'));
const ScanHistory = lazy(() => import('./components/dashboard/ScanHistory'));

// Admin Components - lazy loaded
const AdminDashboard = lazy(() => import('./components/admin/AdminDashboard'));
const UserManagement = lazy(() => import('./components/admin/UserManagement'));

// Constants
import { ROLES } from './utils/constants';

// Lazy loaded pages for help section
const HelpDocumentation = lazy(() => import('./components/help/HelpDocumentation'));
const ContactSupport = lazy(() => import('./components/help/ContactSupport'));

// Component to show during lazy loading
const SuspenseFallback = () => (
  <div className="flex h-full w-full justify-center items-center p-8">
    <LoadingSpinner />
  </div>
);

const App = () => {
  const { isLoading } = useAuth();

  if (isLoading) {
    return (
      <div className="flex h-screen justify-center items-center">
        <LoadingSpinner />
      </div>
    );
  }

  return (
    <Router>
      <Routes>
        {/* Public routes */}
        <Route path="/login" element={<LoginForm />} />
        
        {/* Application layout with sidebar and header */}
        <Route
          path="/"
          element={
            <ProtectedRoute>
              <div className="flex h-screen">
                <Sidebar />
                <div className="flex-1 flex flex-col overflow-hidden">
                  <Header />
                  <main className="flex-1 overflow-auto bg-gray-100">
                    <Routes>
                      <Route path="/" element={<Navigate to="/dashboard" replace />} />
                      <Route path="/dashboard" element={<Dashboard />} />
                      <Route path="/upload" element={<ScanUpload />} />
                      <Route path="/scan/:scanId" element={<ScanResults />} />
                      <Route path="/history" element={<ScanHistory />} />

                      {/* Admin routes */}
                      <Route
                        path="/admin"
                        element={
                          <ProtectedRoute requiredRole={ROLES.ADMIN}>
                            <AdminDashboard />
                          </ProtectedRoute>
                        }
                      />
                      <Route
                        path="/admin/users"
                        element={
                          <ProtectedRoute requiredRole={ROLES.ADMIN}>
                            <UserManagement />
                          </ProtectedRoute>
                        }
                      />

                      {/* Help and support routes */}
                      <Route path="/help" element={<div>Help & Documentation</div>} />
                      <Route path="/contact" element={<div>Contact Support</div>} />

                      {/* Catch all - redirect to dashboard */}
                      <Route path="*" element={<Navigate to="/dashboard" replace />} />
                    </Routes>
                  </main>
                </div>
              </div>
            </ProtectedRoute>
          }
        />
      </Routes>
    </Router>
  );
};

export default App;