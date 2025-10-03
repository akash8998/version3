import React, { useState, useEffect } from 'react';
import axios from 'axios';

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
const API = `${BACKEND_URL}/api`;

const Dashboard = ({ user, onLogout }) => {
  const [statistics, setStatistics] = useState({});
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [activeTab, setActiveTab] = useState('overview');
  
  useEffect(() => {
    fetchStatistics();
  }, []);

  const fetchStatistics = async () => {
    try {
      const token = localStorage.getItem('token');
      const config = {
        headers: { Authorization: `Bearer ${token}` }
      };
      
      // Fetch user statistics
      const userStats = await axios.get(`${API}/users/statistics`, config);
      const vehicleStats = await axios.get(`${API}/vehicles/statistics`, config);
      const jobStats = await axios.get(`${API}/jobs/statistics`, config);
      const shopStats = await axios.get(`${API}/shops/statistics`, config);
      
      setStatistics({
        users: userStats.data,
        vehicles: vehicleStats.data,
        jobs: jobStats.data,
        shops: shopStats.data
      });
    } catch (err) {
      console.error('Error fetching statistics:', err);
      setError('Failed to load dashboard data');
      
      // If unauthorized, logout
      if (err.response?.status === 401) {
        onLogout();
      }
    } finally {
      setLoading(false);
    }
  };

  const handleLogout = () => {
    localStorage.removeItem('token');
    localStorage.removeItem('user');
    onLogout();
  };

  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center">
        <div className="text-xl">Loading dashboard...</div>
      </div>
    );
  }

  if (error) {
    return (
      <div className="min-h-screen flex items-center justify-center">
        <div className="text-red-600">{error}</div>
      </div>
    );
  }

  const StatCard = ({ title, value, subtitle, icon, color = "bg-blue-500" }) => (
    <div className="bg-white overflow-hidden shadow rounded-lg">
      <div className="p-5">
        <div className="flex items-center">
          <div className="flex-shrink-0">
            <div className={`w-8 h-8 ${color} rounded-md flex items-center justify-center`}>
              <span className="text-white text-sm font-bold">{icon}</span>
            </div>
          </div>
          <div className="ml-5 w-0 flex-1">
            <dl>
              <dt className="text-sm font-medium text-gray-500 truncate">{title}</dt>
              <dd>
                <div className="text-lg font-medium text-gray-900">{value}</div>
                {subtitle && <div className="text-sm text-gray-500">{subtitle}</div>}
              </dd>
            </dl>
          </div>
        </div>
      </div>
    </div>
  );

  return (
    <div className="min-h-screen bg-gray-100">
      {/* Header */}
      <header className="bg-white shadow">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="flex justify-between items-center py-6">
            <div>
              <h1 className="text-3xl font-bold text-gray-900">WeFMCG Dashboard</h1>
              <p className="text-sm text-gray-600">Welcome back, {user.first_name} {user.last_name}</p>
            </div>
            <div className="flex items-center space-x-4">
              <span className="text-sm text-gray-500">Role: {user.role}</span>
              <button
                onClick={handleLogout}
                className="bg-red-600 hover:bg-red-700 text-white px-4 py-2 rounded-md text-sm font-medium"
              >
                Logout
              </button>
            </div>
          </div>
        </div>
      </header>

      {/* Navigation Tabs */}
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 mt-6">
        <div className="border-b border-gray-200">
          <nav className="-mb-px flex space-x-8">
            {[
              { key: 'overview', label: 'Overview' },
              { key: 'users', label: 'Users' },
              { key: 'vehicles', label: 'Vehicles' },
              { key: 'jobs', label: 'Jobs & Talent' },
              { key: 'shops', label: 'Shops' }
            ].map((tab) => (
              <button
                key={tab.key}
                onClick={() => setActiveTab(tab.key)}
                className={`whitespace-nowrap py-2 px-1 border-b-2 font-medium text-sm ${
                  activeTab === tab.key
                    ? 'border-indigo-500 text-indigo-600'
                    : 'border-transparent text-gray-500 hover:text-gray-700 hover:border-gray-300'
                }`}
              >
                {tab.label}
              </button>
            ))}
          </nav>
        </div>
      </div>

      {/* Main Content */}
      <main className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-6">
        {activeTab === 'overview' && (
          <div>
            <h2 className="text-lg font-medium text-gray-900 mb-4">System Overview</h2>
            <div className="grid grid-cols-1 gap-5 sm:grid-cols-2 lg:grid-cols-4">
              <StatCard
                title="Total Users"
                value={statistics.users?.total_users || 0}
                subtitle={`${statistics.users?.active_users || 0} active`}
                icon="👥"
                color="bg-blue-500"
              />
              <StatCard
                title="Total Vehicles"
                value={statistics.vehicles?.total_vehicles || 0}
                subtitle={`${statistics.vehicles?.available_vehicles || 0} available`}
                icon="🚗"
                color="bg-green-500"
              />
              <StatCard
                title="Total Candidates"
                value={statistics.jobs?.total_candidates || 0}
                subtitle={`${statistics.jobs?.shortlisted_candidates || 0} shortlisted`}
                icon="💼"
                color="bg-purple-500"
              />
              <StatCard
                title="Total Shops"
                value={statistics.shops?.total_shops || 0}
                subtitle={`${statistics.shops?.total_feedback || 0} feedback`}
                icon="🏪"
                color="bg-orange-500"
              />
            </div>
          </div>
        )}

        {activeTab === 'users' && (
          <div>
            <h2 className="text-lg font-medium text-gray-900 mb-4">User Management</h2>
            <div className="grid grid-cols-1 gap-5 sm:grid-cols-2 lg:grid-cols-3">
              <StatCard title="Online Users" value={statistics.users?.online_users || 0} icon="🟢" />
              <StatCard title="Inactive Users" value={statistics.users?.inactive_users || 0} icon="🔴" />
              <StatCard title="Recent Registrations" value={statistics.users?.recent_users?.length || 0} icon="📝" />
            </div>
            
            {statistics.users?.recent_users && statistics.users.recent_users.length > 0 && (
              <div className="mt-6">
                <h3 className="text-md font-medium text-gray-900 mb-2">Recent Users</h3>
                <div className="bg-white shadow overflow-hidden sm:rounded-md">
                  <ul className="divide-y divide-gray-200">
                    {statistics.users.recent_users.map((user) => (
                      <li key={user.id} className="px-6 py-4">
                        <div className="flex items-center justify-between">
                          <p className="text-sm font-medium text-indigo-600">{user.name}</p>
                          <div className="ml-2 flex-shrink-0 flex">
                            <p className="px-2 inline-flex text-xs leading-5 font-semibold rounded-full bg-green-100 text-green-800">
                              {user.role}
                            </p>
                          </div>
                        </div>
                        <div className="mt-2">
                          <p className="text-sm text-gray-600">{user.email}</p>
                        </div>
                      </li>
                    ))}
                  </ul>
                </div>
              </div>
            )}
          </div>
        )}

        {activeTab === 'vehicles' && (
          <div>
            <h2 className="text-lg font-medium text-gray-900 mb-4">Vehicle Management</h2>
            <div className="grid grid-cols-1 gap-5 sm:grid-cols-2 lg:grid-cols-3">
              <StatCard title="Available Vehicles" value={statistics.vehicles?.available_vehicles || 0} icon="✅" />
              <StatCard title="Total Drivers" value={statistics.vehicles?.total_drivers || 0} icon="👨‍💼" />
              <StatCard title="Active Bookings" value={statistics.vehicles?.active_bookings || 0} icon="📅" />
            </div>
          </div>
        )}

        {activeTab === 'jobs' && (
          <div>
            <h2 className="text-lg font-medium text-gray-900 mb-4">Job & Talent Management</h2>
            <div className="grid grid-cols-1 gap-5 sm:grid-cols-2 lg:grid-cols-3">
              <StatCard title="Active Job Posts" value={statistics.jobs?.active_job_posts || 0} icon="📋" />
              <StatCard title="Immediate Joiners" value={statistics.jobs?.immediate_joiners || 0} icon="⚡" />
              <StatCard title="Recent Candidates" value={statistics.jobs?.recent_candidates || 0} icon="👤" />
            </div>
            
            {statistics.jobs?.top_skills && statistics.jobs.top_skills.length > 0 && (
              <div className="mt-6">
                <h3 className="text-md font-medium text-gray-900 mb-2">Top Skills in Demand</h3>
                <div className="bg-white shadow overflow-hidden sm:rounded-md">
                  <div className="px-6 py-4">
                    <div className="flex flex-wrap gap-2">
                      {statistics.jobs.top_skills.slice(0, 10).map((skill) => (
                        <span
                          key={skill.skill}
                          className="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium bg-blue-100 text-blue-800"
                        >
                          {skill.skill} ({skill.count})
                        </span>
                      ))}
                    </div>
                  </div>
                </div>
              </div>
            )}
          </div>
        )}

        {activeTab === 'shops' && (
          <div>
            <h2 className="text-lg font-medium text-gray-900 mb-4">Shop Management</h2>
            <div className="grid grid-cols-1 gap-5 sm:grid-cols-2 lg:grid-cols-3">
              <StatCard title="Active Shops" value={statistics.shops?.active_shops || 0} icon="🏪" />
              <StatCard title="New Feedback" value={statistics.shops?.new_feedback || 0} icon="📝" />
              <StatCard title="Recommended" value={statistics.shops?.recommended_shops || 0} icon="👍" />
            </div>
            
            {statistics.shops?.feedback_breakdown && (
              <div className="mt-6">
                <h3 className="text-md font-medium text-gray-900 mb-2">Feedback Overview</h3>
                <div className="bg-white shadow overflow-hidden sm:rounded-md">
                  <div className="px-6 py-4">
                    <div className="grid grid-cols-3 gap-4">
                      <div className="text-center">
                        <div className="text-2xl font-bold text-green-600">
                          {statistics.shops.feedback_breakdown.Positive || 0}
                        </div>
                        <div className="text-sm text-gray-500">Positive</div>
                      </div>
                      <div className="text-center">
                        <div className="text-2xl font-bold text-yellow-600">
                          {statistics.shops.feedback_breakdown.Neutral || 0}
                        </div>
                        <div className="text-sm text-gray-500">Neutral</div>
                      </div>
                      <div className="text-center">
                        <div className="text-2xl font-bold text-red-600">
                          {statistics.shops.feedback_breakdown.Negative || 0}
                        </div>
                        <div className="text-sm text-gray-500">Negative</div>
                      </div>
                    </div>
                  </div>
                </div>
              </div>
            )}
          </div>
        )}
      </main>
    </div>
  );
};

export default Dashboard;