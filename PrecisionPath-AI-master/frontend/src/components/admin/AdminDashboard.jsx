import React, { useState, useEffect } from 'react';
import { useApi } from '../../hooks/useApi';
import LoadingSpinner from '../common/LoadingSpinner';
import UserManagement from './UserManagement';

const AdminDashboard = () => {
  const [stats, setStats] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [activeTab, setActiveTab] = useState('overview');
  const { get } = useApi();

  useEffect(() => {
    const fetchAdminStats = async () => {
      try {
        const data = await get('/api/v1/admin/stats');
        setStats(data);
      } catch (err) {
        console.error('Failed to fetch admin stats:', err);
        setError('Failed to load admin dashboard data');
      } finally {
        setLoading(false);
      }
    };

    fetchAdminStats();
  }, [get]);

  if (loading) {
    return (
      <div className="flex justify-center items-center h-64">
        <LoadingSpinner />
      </div>
    );
  }

  if (error) {
    return (
      <div className="bg-red-100 border border-red-400 text-red-700 px-4 py-3 rounded">
        {error}
      </div>
    );
  }

  return (
    <div className="container mx-auto px-4 py-8">
      <h1 className="text-3xl font-bold mb-6">Admin Dashboard</h1>

      {/* Tabs */}
      <div className="border-b border-gray-200 mb-8">
        <nav className="-mb-px flex space-x-8">
          <button
            onClick={() => setActiveTab('overview')}
            className={`${
              activeTab === 'overview'
                ? 'border-indigo-500 text-indigo-600'
                : 'border-transparent text-gray-500 hover:text-gray-700 hover:border-gray-300'
            } whitespace-nowrap py-4 px-1 border-b-2 font-medium text-sm`}
          >
            Overview
          </button>
          <button
            onClick={() => setActiveTab('users')}
            className={`${
              activeTab === 'users'
                ? 'border-indigo-500 text-indigo-600'
                : 'border-transparent text-gray-500 hover:text-gray-700 hover:border-gray-300'
            } whitespace-nowrap py-4 px-1 border-b-2 font-medium text-sm`}
          >
            User Management
          </button>
          <button
            onClick={() => setActiveTab('billing')}
            className={`${
              activeTab === 'billing'
                ? 'border-indigo-500 text-indigo-600'
                : 'border-transparent text-gray-500 hover:text-gray-700 hover:border-gray-300'
            } whitespace-nowrap py-4 px-1 border-b-2 font-medium text-sm`}
          >
            Billing
          </button>
          <button
            onClick={() => setActiveTab('system')}
            className={`${
              activeTab === 'system'
                ? 'border-indigo-500 text-indigo-600'
                : 'border-transparent text-gray-500 hover:text-gray-700 hover:border-gray-300'
            } whitespace-nowrap py-4 px-1 border-b-2 font-medium text-sm`}
          >
            System Health
          </button>
        </nav>
      </div>

      {/* Tab Content */}
      {activeTab === 'overview' && (
        <div>
          <div className="grid grid-cols-1 md:grid-cols-4 gap-6 mb-8">
            <div className="bg-white rounded-lg shadow p-6">
              <h3 className="text-gray-500 text-sm font-medium mb-2">Total Users</h3>
              <div className="flex items-baseline">
                <span className="text-3xl font-bold text-gray-900">{stats?.userCount || 0}</span>
              </div>
            </div>
            
            <div className="bg-white rounded-lg shadow p-6">
              <h3 className="text-gray-500 text-sm font-medium mb-2">Total Scans</h3>
              <div className="flex items-baseline">
                <span className="text-3xl font-bold text-gray-900">{stats?.totalScans || 0}</span>
              </div>
            </div>
            
            <div className="bg-white rounded-lg shadow p-6">
              <h3 className="text-gray-500 text-sm font-medium mb-2">Issues Detected</h3>
              <div className="flex items-baseline">
                <span className="text-3xl font-bold text-red-600">{stats?.totalFindings || 0}</span>
              </div>
            </div>
            
            <div className="bg-white rounded-lg shadow p-6">
              <h3 className="text-gray-500 text-sm font-medium mb-2">System Health</h3>
              <div className="flex items-baseline">
                <span className={`text-3xl font-bold ${stats?.systemHealth === 'Healthy' ? 'text-green-600' : 'text-yellow-600'}`}>
                  {stats?.systemHealth || 'Unknown'}
                </span>
              </div>
            </div>
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-2 gap-8">
            <div className="bg-white rounded-lg shadow overflow-hidden">
              <div className="px-6 py-5 border-b border-gray-200">
                <h3 className="text-lg font-medium text-gray-900">Usage Over Time</h3>
              </div>
              <div className="p-6">
                <div className="h-64 bg-gray-100 rounded flex items-center justify-center">
                  <p className="text-gray-500">Usage chart visualization goes here</p>
                </div>
              </div>
            </div>

            <div className="bg-white rounded-lg shadow overflow-hidden">
              <div className="px-6 py-5 border-b border-gray-200">
                <h3 className="text-lg font-medium text-gray-900">Recent System Activity</h3>
              </div>
              <div className="p-6">
                <ul className="divide-y divide-gray-200">
                  {stats?.recentActivity?.map((activity, index) => (
                    <li key={index} className="py-3">
                      <div className="flex space-x-3">
                        <div className={`h-6 w-6 rounded-full flex items-center justify-center ${
                          activity.type === 'error' ? 'bg-red-100 text-red-600' :
                          activity.type === 'warning' ? 'bg-yellow-100 text-yellow-600' :
                          'bg-blue-100 text-blue-600'
                        }`}>
                          <span className="text-xs">{activity.type.charAt(0).toUpperCase()}</span>
                        </div>
                        <div className="flex-1 space-y-1">
                          <div className="flex items-center justify-between">
                            <h3 className="text-sm font-medium">{activity.message}</h3>
                            <p className="text-xs text-gray-500">{activity.time}</p>
                          </div>
                          <p className="text-sm text-gray-500">{activity.details}</p>
                        </div>
                      </div>
                    </li>
                  )) || (
                    <li className="py-3 text-center text-gray-500">No recent activity</li>
                  )}
                </ul>
              </div>
            </div>
          </div>
        </div>
      )}

      {activeTab === 'users' && <UserManagement />}
      
      {activeTab === 'billing' && (
        <div className="bg-white rounded-lg shadow overflow-hidden">
          <div className="px-6 py-5 border-b border-gray-200">
            <h3 className="text-lg font-medium text-gray-900">Billing Management</h3>
          </div>
          <div className="p-6">
            <p className="text-gray-500">Billing management interface goes here</p>
          </div>
        </div>
      )}

      {activeTab === 'system' && (
        <div className="bg-white rounded-lg shadow overflow-hidden">
          <div className="px-6 py-5 border-b border-gray-200">
            <h3 className="text-lg font-medium text-gray-900">System Health Dashboard</h3>
          </div>
          <div className="p-6">
            <p className="text-gray-500">System monitoring dashboard goes here</p>
          </div>
        </div>
      )}
    </div>
  );
};

export default AdminDashboard;
