import React from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { useAuth } from '../../hooks/useAuth';

const Header = () => {
  const { user, logout } = useAuth();
  const navigate = useNavigate();

  const handleLogout = () => {
    logout();
    navigate('/login');
  };

  return (
    <header className="bg-white shadow">
      <div className="mx-auto px-4 sm:px-6 lg:px-8">
        <div className="flex justify-between h-16">
          <div className="flex">
            <div className="flex-shrink-0 flex items-center">
              <Link to="/" className="flex items-center">
                <span className="h-8 w-8 bg-indigo-600 rounded-md flex items-center justify-center text-white font-bold text-lg mr-2">
                  P
                </span>
                <span className="text-xl font-bold text-gray-900">PrecisionPath AI</span>
              </Link>
            </div>
          </div>
          
          {user && (
            <div className="flex items-center">
              <div className="hidden md:ml-4 md:flex md:items-center">
                <div className="relative">
                  <div className="flex items-center">
                    <div className="flex-shrink-0">
                      <div className="h-8 w-8 rounded-full bg-gray-200 flex items-center justify-center">
                        <span className="font-medium text-gray-700">
                          {user.firstName?.charAt(0) || ''}{user.lastName?.charAt(0) || ''}
                        </span>
                      </div>
                    </div>
                    <div className="ml-3">
                      <div className="text-sm font-medium text-gray-700 group-hover:text-gray-900">
                        {user.firstName} {user.lastName}
                      </div>
                      <div className="text-xs font-medium text-gray-500 group-hover:text-gray-700">
                        {user.role}
                      </div>
                    </div>
                  </div>
                </div>
                
                <div className="ml-4 relative">
                  <button
                    onClick={handleLogout}
                    className="text-gray-600 hover:text-gray-900 px-3 py-2 rounded-md text-sm font-medium"
                  >
                    Logout
                  </button>
                </div>
              </div>
            </div>
          )}
        </div>
      </div>
    </header>
  );
};

export default Header;
