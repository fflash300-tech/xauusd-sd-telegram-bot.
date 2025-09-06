import React, { useState } from 'react';
import axios from 'axios';

const BotControls = ({ onAction }) => {
  const [loading, setLoading] = useState(false);
  const [message, setMessage] = useState('');

  const handleStart = async () => {
    setLoading(true);
    setMessage('');
    try {
      const res = await axios.post('http://localhost:5000/api/start');
      setMessage(res.data.message);
      onAction(); // Trigger data refresh in parent
    } catch (err) {
      setMessage(err.response?.data?.message || 'Failed to start bot.');
    } finally {
      setLoading(false);
    }
  };

  const handleStop = async () => {
    setLoading(true);
    setMessage('');
    try {
      const res = await axios.post('http://localhost:5000/api/stop');
      setMessage(res.data.message);
      onAction(); // Trigger data refresh in parent
    } catch (err) {
      setMessage(err.response?.data?.message || 'Failed to stop bot.');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div>
      <button onClick={handleStart} disabled={loading} className="btn btn-start">
        Start Bot
      </button>
      <button onClick={handleStop} disabled={loading} className="btn btn-stop">
        Stop Bot
      </button>
      {message && <p style={{ marginTop: '10px' }}>{message}</p>}
    </div>
  );
};

export default BotControls;
