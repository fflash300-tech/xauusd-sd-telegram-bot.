import React, { useState, useEffect } from 'react';
import axios from 'axios';

// Import all the child components
import BotControls from './BotControls';
import Status from './Status';
import LiveTrades from './LiveTrades';
import TradeHistory from './TradeHistory';
import Logs from './Logs';

// --- Explanation for Beginners ---
// What is this component?
// This is the main dashboard, the central hub for all information and controls after you "log in".
//
// How does it work?
// 1. It uses `useState` to create a `data` object in its state. This object will hold all the
//    information we get from the backend (bot status, trades, logs).
// 2. It uses the `useEffect` hook, which is a special React function that runs side effects.
//    In this case, the side effect is fetching data from our API.
// 3. Inside `useEffect`, we define a `fetchData` function that makes a GET request to our
//    backend's `/api/status` endpoint.
// 4. We call `fetchData` immediately when the component loads.
// 5. We then use `setInterval` to call `fetchData` again every 5 seconds (5000 milliseconds).
//    This keeps the dashboard updated with the latest information automatically.
// 6. The `return` statement in `useEffect` cleans up the interval when the component is unmounted,
//    preventing memory leaks.
// 7. Finally, it renders all the smaller, specialized components, passing the relevant pieces of
//    the `data` state down to them as "props".

const Dashboard = () => {
  const [data, setData] = useState({
    bot_status: 'loading...',
    live_trades: [],
    trade_history: [],
    logs: []
  });
  const [error, setError] = useState('');

  useEffect(() => {
    const fetchData = async () => {
      try {
        const response = await axios.get('http://localhost:5000/api/status');
        setData(response.data);
        setError(''); // Clear previous errors on successful fetch
      } catch (err) {
        const errorMessage = err.response?.data?.message || 'Failed to fetch status from backend.';
        setError(errorMessage);
        console.error(err);
      }
    };

    // Fetch data immediately on component mount
    fetchData();

    // Then, set up an interval to fetch data every 5 seconds
    const intervalId = setInterval(fetchData, 5000);

    // This is a cleanup function that React runs when the component is removed from the screen.
    // It's important to clear the interval to prevent it from running forever in the background.
    return () => clearInterval(intervalId);
  }, []); // The empty array `[]` means this useEffect runs only once on mount.

  const handleBotAction = () => {
    // This function will be passed to BotControls to trigger a re-fetch immediately
    // after starting or stopping the bot, so the status updates instantly.
    setTimeout(() => {
        axios.get('http://localhost:5000/api/status').then(response => setData(response.data));
    }, 1000); // Wait 1 second for the backend to process the action
  }

  return (
    <div className="dashboard">
      <div className="dashboard-card">
        <h2>Bot Control</h2>
        <Status status={data.bot_status} />
        <BotControls onAction={handleBotAction} />
        {error && <p style={{ color: 'var(--error-color)'}}>{error}</p>}
      </div>

      <div className="dashboard-card">
        <LiveTrades trades={data.live_trades} />
      </div>

      <div className="dashboard-card">
        <TradeHistory trades={data.trade_history} />
      </div>

      <div className="dashboard-card">
        <Logs logs={data.logs} />
      </div>
    </div>
  );
};

export default Dashboard;
