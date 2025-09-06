import React, { useState } from 'react';
import Login from './components/Login';
import Dashboard from './components/Dashboard';
import './App.css';

// --- Explanation for Beginners ---
// What is this file?
// This is the main component of our React application. Think of it as the root from which all other
// components branch out.
//
// How does it work?
// 1. It imports React and the `useState` hook, which allows components to have "state" (data that can change).
// 2. It imports our other components (`Login`, `Dashboard`) and our main stylesheet (`App.css`).
// 3. It uses `useState('isLoggedIn', false)` to create a state variable. When `isLoggedIn` is `false`,
//    it displays the Login component. When it becomes `true`, the app re-renders and displays the Dashboard.
// 4. It passes the `setIsLoggedIn` function down to the `Login` component as a "prop". This allows the
//    Login component to tell its parent (`App.js`) to change the state when the user successfully logs in.

function App() {
  // useState is a React "hook" that lets us add state to functional components.
  // 'isLoggedIn' will hold the current state (true or false).
  // 'setIsLoggedIn' is the function we use to update that state.
  const [isLoggedIn, setIsLoggedIn] = useState(false);

  return (
    <div className="App">
      <header>
        <h1>Trading Bot Dashboard</h1>
      </header>
      <main>
        {/* This is a conditional render. It checks the value of isLoggedIn. */}
        {!isLoggedIn ? (
          // If the user is NOT logged in, show the Login component.
          // We pass the setIsLoggedIn function so the Login component can update our state.
          <Login onLoginSuccess={() => setIsLoggedIn(true)} />
        ) : (
          // If the user IS logged in, show the Dashboard component.
          <Dashboard />
        )}
      </main>
    </div>
  );
}

export default App;
