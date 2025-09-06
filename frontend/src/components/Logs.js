import React from 'react';

const Logs = ({ logs }) => {
  return (
    <div>
      <h3>Bot Logs</h3>
      <div className="logs-container">
        {logs && logs.length > 0 ? (
          logs.map((log) => (
            <div key={log.id} className={`log-entry log-${log.level}`}>
              <span>[{new Date(log.timestamp).toLocaleTimeString()}]</span>
              <span>[{log.level}]</span>
              <span>: {log.message}</span>
            </div>
          ))
        ) : (
          <p>No logs available.</p>
        )}
      </div>
    </div>
  );
};

export default Logs;
