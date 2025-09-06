import React from 'react';

const Status = ({ status }) => {
  const statusClassName = status === 'running' ? 'status-running' : 'status-stopped';

  return (
    <div style={{ marginBottom: '15px' }}>
      <h3>Current Status</h3>
      <div className={`status-indicator ${statusClassName}`}>
        {status}
      </div>
    </div>
  );
};

export default Status;
