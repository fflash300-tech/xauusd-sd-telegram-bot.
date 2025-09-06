import React, { useState } from 'react';
import axios from 'axios';

// --- Explanation for Beginners ---
// What is this component?
// This is the login screen for our application. Since our backend uses credentials from a file,
// this isn't a traditional username/password login. Instead, it's a "Connect" button that
// verifies the backend can successfully connect to the MT5 terminal.
//
// How does it work?
// 1. It uses a `useState` hook to manage its own state: `isLoading` (to show a "Loading..." message)
//    and `error` (to display any error messages from the backend).
// 2. When the "Connect" button is clicked, the `handleLogin` function is called.
// 3. `handleLogin` uses the `axios` library to send a POST request to our backend API at
//    `http://localhost:5000/api/login`.
// 4. If the request is successful (a 2xx status code), it calls the `onLoginSuccess()` function
//    that was passed in from `App.js`. This tells `App.js` to render the Dashboard.
// 5. If the request fails, it catches the error and updates the `error` state to display a
//    user-friendly message.

const Login = ({ onLoginSuccess }) => {
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState('');

  const handleLogin = async () => {
    setIsLoading(true);
    setError('');

    try {
      // The frontend (running on port 3000) calls the backend (running on port 5000).
      // This is a cross-origin request, which is why we needed to enable CORS on the backend.
      const response = await axios.post('http://localhost:5000/api/login');

      if (response.data.status === 'success') {
        // If login is successful, call the function passed from the parent App component.
        onLoginSuccess();
      } else {
        setError(response.data.message || 'An unknown error occurred.');
      }
    } catch (err) {
      // This block catches network errors or errors from the backend (like 500 Internal Server Error).
      const errorMessage = err.response?.data?.message || 'Failed to connect to the backend. Is it running?';
      setError(errorMessage);
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <div className="login-container">
      <h2>Connect to Trading Bot</h2>
      <p>Click the button to verify the connection to the MetaTrader 5 terminal.</p>

      <button onClick={handleLogin} disabled={isLoading} className="btn btn-primary">
        {isLoading ? 'Connecting...' : 'Connect'}
      </button>

      {error && <p style={{ color: 'var(--error-color)', marginTop: '15px' }}>Error: {error}</p>}
    </div>
  );
};

export default Login;
