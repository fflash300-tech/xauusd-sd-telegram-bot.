import React from 'react';

const TradeHistory = ({ trades }) => {
  return (
    <div>
      <h3>Recent Trade History</h3>
      <table>
        <thead>
          <tr>
            <th>Symbol</th>
            <th>Type</th>
            <th>Entry Price</th>
            <th>Exit Price</th>
            <th>P/L</th>
            <th>Exit Time</th>
          </tr>
        </thead>
        <tbody>
          {trades && trades.length > 0 ? (
            trades.map((trade) => (
              <tr key={trade.id}>
                <td>{trade.symbol}</td>
                <td>{trade.trade_type}</td>
                <td>{trade.entry_price}</td>
                <td>{trade.exit_price}</td>
                <td style={{ color: trade.profit_loss >= 0 ? 'var(--success-color)' : 'var(--error-color)' }}>
                  {trade.profit_loss?.toFixed(2)}
                </td>
                <td>{new Date(trade.exit_time).toLocaleString()}</td>
              </tr>
            ))
          ) : (
            <tr>
              <td colSpan="6">No trade history found.</td>
            </tr>
          )}
        </tbody>
      </table>
    </div>
  );
};

export default TradeHistory;
