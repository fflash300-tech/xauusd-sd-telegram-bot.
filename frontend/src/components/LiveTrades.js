import React from 'react';

const LiveTrades = ({ trades }) => {
  return (
    <div>
      <h3>Live Trades</h3>
      <table>
        <thead>
          <tr>
            <th>Symbol</th>
            <th>Type</th>
            <th>Lots</th>
            <th>Entry Price</th>
            <th>Entry Time</th>
            <th>SL</th>
            <th>TP</th>
          </tr>
        </thead>
        <tbody>
          {trades && trades.length > 0 ? (
            trades.map((trade) => (
              <tr key={trade.id}>
                <td>{trade.symbol}</td>
                <td>{trade.trade_type}</td>
                <td>{trade.lot_size}</td>
                <td>{trade.entry_price}</td>
                <td>{new Date(trade.entry_time).toLocaleString()}</td>
                <td>{trade.stop_loss}</td>
                <td>{trade.take_profit}</td>
              </tr>
            ))
          ) : (
            <tr>
              <td colSpan="7">No live trades at the moment.</td>
            </tr>
          )}
        </tbody>
      </table>
    </div>
  );
};

export default LiveTrades;
