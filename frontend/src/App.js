import { useState, useEffect } from "react";
import "./App.css";
import Login from "./components/Login";
import Register from "./components/Register";
import Dashboard from "./components/Dashboard";
import axios from "axios";

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
const API = `${BACKEND_URL}/api`;

function App() {
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(true);
  const [showRegister, setShowRegister] = useState(false);

  useEffect(() => {
    // Check if user is already logged in
    const token = localStorage.getItem('token');
    const savedUser = localStorage.getItem('user');
    
    if (token && savedUser) {
      try {
        const userData = JSON.parse(savedUser);
        setUser(userData);
        
        // Test API connection
        testApiConnection();
      } catch (error) {
        console.error('Error parsing saved user data:', error);
        localStorage.removeItem('token');
        localStorage.removeItem('user');
      }
    }
    
    setLoading(false);
  }, []);

  const testApiConnection = async () => {
    try {
      const response = await axios.get(`${API}/`);
      console.log('✅ WeFMCG API Connected:', response.data.message);
    } catch (error) {
      console.error('❌ API Connection Failed:', error.message);
    }
  };

  const handleLogin = (loginData) => {
    console.log('Login successful:', loginData);
    setUser(loginData.user);
    setShowRegister(false);
  };

  const handleRegister = (registerData) => {
    console.log('Registration successful:', registerData);
    // Registration successful message is already shown in Register component
    // Will switch to login automatically after success
  };

  const handleLogout = () => {
    console.log('User logged out');
    setUser(null);
    setShowRegister(false);
    localStorage.removeItem('token');
    localStorage.removeItem('user');
  };

  const switchToRegister = () => {
    setShowRegister(true);
  };

  const switchToLogin = () => {
    setShowRegister(false);
  };

  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-gray-100">
        <div className="text-center">
          <div className="animate-spin rounded-full h-32 w-32 border-b-2 border-indigo-600 mx-auto"></div>
          <p className="mt-4 text-lg text-gray-600">Loading WeFMCG Platform...</p>
        </div>
      </div>
    );
  }

  return (
    <div className="App">
      {user ? (
        <Dashboard user={user} onLogout={handleLogout} />
      ) : showRegister ? (
        <Register onRegister={handleRegister} onSwitchToLogin={switchToLogin} />
      ) : (
        <Login onLogin={handleLogin} onSwitchToRegister={switchToRegister} />
      )}
    </div>
  );
}

export default App;
