import React, { useState, useEffect } from 'react';
import { useAuth } from '../../hooks/useAuth';
import { useApi } from '../../hooks/useApi';
import LoadingSpinner from '../common/LoadingSpinner';
import ScanHistory from './ScanHistory';

const Dashboard = () => {
  const { user } = useAuth();
  const [stats, setStats] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const { get } = useApi();

  useEffect(() => {
    const fetchStats = async () => {
      try {
        const data = await get('/api/v1/scans/stats');
        setStats(data);
      } catch (err) {
        setError('Failed to load dashboard data');
        console.error(err);
      } finally {
        setLoading(false);
      }
    };
    
    fetchStats();
  }, [get]);

  if (loading) {
    return <LoadingSpinner />;
  }

  if (error) {
    return (
      <div className="p-4 text-red-500">
        {error}
      </div>
    );
  }

  return (
    <div className="container mx-auto px-4 py-8">
      <h1 className="text-3xl font-bold mb-6">Welcome, {user?.firstName || 'User'}</h1>
      
      {/* Stats Overview */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-6 mb-8">
        <div className="bg-white rounded-lg shadow p-6">
          <h3 className="text-gray-500 text-sm font-medium mb-2">Total Scans</h3>
          <div className="flex items-baseline">
            <span className="text-3xl font-bold text-gray-900">{stats?.totalScans || 0}</span>
          </div>
        </div>
        
        <div className="bg-white rounded-lg shadow p-6">
          <h3 className="text-gray-500 text-sm font-medium mb-2">Pending Analysis</h3>
          <div className="flex items-baseline">
            <span className="text-3xl font-bold text-yellow-600">{stats?.pendingScans || 0}</span>
          </div>
        </div>
        
        <div className="bg-white rounded-lg shadow p-6">
          <h3 className="text-gray-500 text-sm font-medium mb-2">Findings Detected</h3>
          <div className="flex items-baseline">
            <span className="text-3xl font-bold text-red-600">{stats?.findingsCount || 0}</span>
          </div>
        </div>
      </div>
      
      {/* Recent Scans */}
      <div className="bg-white rounded-lg shadow overflow-hidden">
        <div className="px-6 py-5 border-b border-gray-200">
          <h3 className="text-lg font-medium text-gray-900">Recent Scan Activity</h3>
        </div>
        <ScanHistory limit={5} />
      </div>
    </div>
  );
};

export default Dashboard;
