"""
Storage Module
Handles SQLite database operations for trades, zones, and statistics
"""

import sqlite3
import json
import logging
from datetime import datetime
from typing import List, Dict, Optional, Any
from pathlib import Path

from config import config

logger = logging.getLogger(__name__)

class DatabaseManager:
    """Main database management class"""
    
    def __init__(self, db_path: Optional[str] = None):
        if db_path is None:
            db_path = config.data.DATABASE_PATH
        
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        
        # Initialize database
        self._init_database()
    
    def _init_database(self):
        """Initialize database tables"""
        
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                
                # Create zones table
                cursor.execute('''
                    CREATE TABLE IF NOT EXISTS zones (
                        id TEXT PRIMARY KEY,
                        zone_type TEXT NOT NULL,
                        strength TEXT NOT NULL,
                        low_price REAL NOT NULL,
                        high_price REAL NOT NULL,
                        created_at TEXT NOT NULL,
                        tested_count INTEGER DEFAULT 0,
                        is_fresh BOOLEAN DEFAULT 1,
                        base_candles TEXT,
                        departure_strength REAL DEFAULT 0.0,
                        is_active BOOLEAN DEFAULT 1,
                        invalidated_at TEXT
                    )
                ''')
                
                # Create signals table
                cursor.execute('''
                    CREATE TABLE IF NOT EXISTS signals (
                        id TEXT PRIMARY KEY,
                        zone_id TEXT NOT NULL,
                        signal_type TEXT NOT NULL,
                        entry_price REAL NOT NULL,
                        stop_loss REAL NOT NULL,
                        take_profits TEXT NOT NULL,
                        confidence TEXT NOT NULL,
                        confirmation_type TEXT NOT NULL,
                        timestamp TEXT NOT NULL,
                        risk_reward_ratios TEXT,
                        executed BOOLEAN DEFAULT 0,
                        FOREIGN KEY (zone_id) REFERENCES zones (id)
                    )
                ''')
                
                # Create trades table
                cursor.execute('''
                    CREATE TABLE IF NOT EXISTS trades (
                        id TEXT PRIMARY KEY,
                        signal_id TEXT NOT NULL,
                        zone_id TEXT NOT NULL,
                        trade_number INTEGER NOT NULL,
                        order_type TEXT NOT NULL,
                        entry_price REAL NOT NULL,
                        stop_loss REAL NOT NULL,
                        take_profit REAL NOT NULL,
                        lot_size REAL NOT NULL,
                        entry_time TEXT NOT NULL,
                        exit_time TEXT,
                        exit_price REAL,
                        profit_loss REAL,
                        status TEXT DEFAULT 'open',
                        close_reason TEXT,
                        risk_reward_ratio REAL,
                        commission REAL DEFAULT 0.0,
                        swap REAL DEFAULT 0.0,
                        FOREIGN KEY (signal_id) REFERENCES signals (id),
                        FOREIGN KEY (zone_id) REFERENCES zones (id)
                    )
                ''')
                
                # Create daily_stats table
                cursor.execute('''
                    CREATE TABLE IF NOT EXISTS daily_stats (
                        date TEXT PRIMARY KEY,
                        total_trades INTEGER DEFAULT 0,
                        winning_trades INTEGER DEFAULT 0,
                        losing_trades INTEGER DEFAULT 0,
                        total_profit REAL DEFAULT 0.0,
                        total_loss REAL DEFAULT 0.0,
                        max_drawdown REAL DEFAULT 0.0,
                        zones_detected INTEGER DEFAULT 0,
                        signals_generated INTEGER DEFAULT 0
                    )
                ''')
                
                # Create bot_settings table
                cursor.execute('''
                    CREATE TABLE IF NOT EXISTS bot_settings (
                        key TEXT PRIMARY KEY,
                        value TEXT NOT NULL,
                        updated_at TEXT NOT NULL
                    )
                ''')
                
                # Create indexes for better performance
                cursor.execute('CREATE INDEX IF NOT EXISTS idx_zones_created_at ON zones(created_at)')
                cursor.execute('CREATE INDEX IF NOT EXISTS idx_signals_timestamp ON signals(timestamp)')
                cursor.execute('CREATE INDEX IF NOT EXISTS idx_trades_entry_time ON trades(entry_time)')
                cursor.execute('CREATE INDEX IF NOT EXISTS idx_trades_status ON trades(status)')
                
                conn.commit()
                logger.info("Database initialized successfully")
                
        except Exception as e:
            logger.error(f"Error initializing database: {e}")
            raise
    
    def save_zone(self, zone) -> bool:
        """Save a zone to database"""
        
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                
                cursor.execute('''
                    INSERT OR REPLACE INTO zones 
                    (id, zone_type, strength, low_price, high_price, created_at, 
                     tested_count, is_fresh, base_candles, departure_strength, is_active)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ''', (
                    zone.id,
                    zone.zone_type,
                    zone.strength,
                    zone.low,
                    zone.high,
                    zone.created_at.isoformat(),
                    zone.tested_count,
                    zone.is_fresh,
                    json.dumps(zone.base_candles),
                    zone.departure_strength,
                    True
                ))
                
                conn.commit()
                return True
                
        except Exception as e:
            logger.error(f"Error saving zone {zone.id}: {e}")
            return False
    
    def save_signal(self, signal) -> bool:
        """Save a signal to database"""
        
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                
                cursor.execute('''
                    INSERT OR REPLACE INTO signals 
                    (id, zone_id, signal_type, entry_price, stop_loss, take_profits,
                     confidence, confirmation_type, timestamp, risk_reward_ratios)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ''', (
                    signal.id,
                    signal.zone_id,
                    signal.signal_type,
                    signal.entry_price,
                    signal.stop_loss,
                    json.dumps(signal.take_profits),
                    signal.confidence,
                    signal.confirmation_type,
                    signal.timestamp.isoformat(),
                    json.dumps(signal.risk_reward_ratios)
                ))
                
                conn.commit()
                return True
                
        except Exception as e:
            logger.error(f"Error saving signal {signal.id}: {e}")
            return False
    
    def save_trade(self, trade: Dict) -> bool:
        """Save a trade to database"""
        
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                
                cursor.execute('''
                    INSERT OR REPLACE INTO trades 
                    (id, signal_id, zone_id, trade_number, order_type, entry_price,
                     stop_loss, take_profit, lot_size, entry_time, exit_time, exit_price,
                     profit_loss, status, close_reason, risk_reward_ratio, commission, swap)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ''', (
                    trade['id'],
                    trade['signal_id'],
                    trade['zone_id'],
                    trade['trade_number'],
                    trade['order_type'],
                    trade['entry_price'],
                    trade['stop_loss'],
                    trade['take_profit'],
                    trade['lot_size'],
                    trade['entry_time'],
                    trade.get('exit_time'),
                    trade.get('exit_price'),
                    trade.get('profit_loss'),
                    trade.get('status', 'open'),
                    trade.get('close_reason'),
                    trade.get('risk_reward_ratio'),
                    trade.get('commission', 0.0),
                    trade.get('swap', 0.0)
                ))
                
                conn.commit()
                return True
                
        except Exception as e:
            logger.error(f"Error saving trade {trade['id']}: {e}")
            return False
    
    def update_trade_status(self, trade_id: str, status: str, exit_price: Optional[float] = None,
                           profit_loss: Optional[float] = None, close_reason: Optional[str] = None) -> bool:
        """Update trade status and close information"""
        
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                
                update_fields = ['status = ?']
                values: List[Any] = [status]
                
                if exit_price is not None:
                    update_fields.append('exit_price = ?')
                    values.append(exit_price)
                
                if profit_loss is not None:
                    update_fields.append('profit_loss = ?')
                    values.append(profit_loss)
                
                if close_reason is not None:
                    update_fields.append('close_reason = ?')
                    values.append(close_reason)
                
                # Always update exit_time when closing
                if status in ['closed', 'cancelled']:
                    update_fields.append('exit_time = ?')
                    values.append(datetime.now().isoformat())
                
                values.append(trade_id)  # For WHERE clause
                
                query = f'''
                    UPDATE trades 
                    SET {', '.join(update_fields)}
                    WHERE id = ?
                '''
                
                cursor.execute(query, values)
                conn.commit()
                
                return cursor.rowcount > 0
                
        except Exception as e:
            logger.error(f"Error updating trade {trade_id}: {e}")
            return False
    
    def get_open_trades(self) -> List[Dict]:
        """Get all open trades"""
        
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                
                cursor.execute('''
                    SELECT * FROM trades 
                    WHERE status = 'open'
                    ORDER BY entry_time DESC
                ''')
                
                columns = [desc[0] for desc in cursor.description]
                trades = []
                
                for row in cursor.fetchall():
                    trade = dict(zip(columns, row))
                    trades.append(trade)
                
                return trades
                
        except Exception as e:
            logger.error(f"Error getting open trades: {e}")
            return []
    
    def get_active_zones(self) -> List[Dict]:
        """Get all active zones"""
        
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                
                cursor.execute('''
                    SELECT * FROM zones 
                    WHERE is_active = 1
                    ORDER BY created_at DESC
                ''')
                
                columns = [desc[0] for desc in cursor.description]
                zones = []
                
                for row in cursor.fetchall():
                    zone = dict(zip(columns, row))
                    # Parse JSON fields
                    if zone['base_candles']:
                        zone['base_candles'] = json.loads(zone['base_candles'])
                    zones.append(zone)
                
                return zones
                
        except Exception as e:
            logger.error(f"Error getting active zones: {e}")
            return []
    
    def get_trade_history(self, limit: int = 100) -> List[Dict]:
        """Get trade history"""
        
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                
                cursor.execute('''
                    SELECT * FROM trades 
                    ORDER BY entry_time DESC
                    LIMIT ?
                ''', (limit,))
                
                columns = [desc[0] for desc in cursor.description]
                trades = []
                
                for row in cursor.fetchall():
                    trade = dict(zip(columns, row))
                    trades.append(trade)
                
                return trades
                
        except Exception as e:
            logger.error(f"Error getting trade history: {e}")
            return []
    
    def get_trading_statistics(self, days: int = 30) -> Dict:
        """Get trading statistics for specified period"""
        
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                
                # Get recent trades
                cursor.execute('''
                    SELECT * FROM trades 
                    WHERE status = 'closed' 
                    AND exit_time >= datetime('now', '-{} days')
                    ORDER BY exit_time DESC
                '''.format(days))
                
                columns = [desc[0] for desc in cursor.description]
                trades = [dict(zip(columns, row)) for row in cursor.fetchall()]
                
                if not trades:
                    return {
                        'total_trades': 0,
                        'winning_trades': 0,
                        'losing_trades': 0,
                        'win_rate': 0.0,
                        'total_profit': 0.0,
                        'average_win': 0.0,
                        'average_loss': 0.0,
                        'profit_factor': 0.0,
                        'max_consecutive_wins': 0,
                        'max_consecutive_losses': 0
                    }
                
                # Calculate statistics
                total_trades = len(trades)
                winning_trades = sum(1 for t in trades if t['profit_loss'] > 0)
                losing_trades = sum(1 for t in trades if t['profit_loss'] < 0)
                
                win_rate = (winning_trades / total_trades * 100) if total_trades > 0 else 0.0
                
                total_profit = sum(t['profit_loss'] for t in trades)
                
                wins = [t['profit_loss'] for t in trades if t['profit_loss'] > 0]
                losses = [abs(t['profit_loss']) for t in trades if t['profit_loss'] < 0]
                
                average_win = sum(wins) / len(wins) if wins else 0.0
                average_loss = sum(losses) / len(losses) if losses else 0.0
                
                total_wins = sum(wins)
                total_losses = sum(losses)
                profit_factor = total_wins / total_losses if total_losses > 0 else 0.0
                
                # Calculate consecutive wins/losses
                max_consecutive_wins = 0
                max_consecutive_losses = 0
                current_consecutive_wins = 0
                current_consecutive_losses = 0
                
                for trade in trades:
                    if trade['profit_loss'] > 0:
                        current_consecutive_wins += 1
                        current_consecutive_losses = 0
                        max_consecutive_wins = max(max_consecutive_wins, current_consecutive_wins)
                    elif trade['profit_loss'] < 0:
                        current_consecutive_losses += 1
                        current_consecutive_wins = 0
                        max_consecutive_losses = max(max_consecutive_losses, current_consecutive_losses)
                
                return {
                    'total_trades': total_trades,
                    'winning_trades': winning_trades,
                    'losing_trades': losing_trades,
                    'win_rate': win_rate,
                    'total_profit': total_profit,
                    'average_win': average_win,
                    'average_loss': average_loss,
                    'profit_factor': profit_factor,
                    'max_consecutive_wins': max_consecutive_wins,
                    'max_consecutive_losses': max_consecutive_losses
                }
                
        except Exception as e:
            logger.error(f"Error getting statistics: {e}")
            return {}
    
    def save_bot_setting(self, key: str, value: Any) -> bool:
        """Save bot setting"""
        
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                
                cursor.execute('''
                    INSERT OR REPLACE INTO bot_settings (key, value, updated_at)
                    VALUES (?, ?, ?)
                ''', (key, json.dumps(value), datetime.now().isoformat()))
                
                conn.commit()
                return True
                
        except Exception as e:
            logger.error(f"Error saving bot setting {key}: {e}")
            return False
    
    def get_bot_setting(self, key: str, default: Optional[Any] = None) -> Any:
        """Get bot setting"""
        
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                
                cursor.execute('SELECT value FROM bot_settings WHERE key = ?', (key,))
                result = cursor.fetchone()
                
                if result:
                    return json.loads(result[0])
                else:
                    return default
                    
        except Exception as e:
            logger.error(f"Error getting bot setting {key}: {e}")
            return default
    
    def invalidate_zone(self, zone_id: str, reason: str = "Price invalidation") -> bool:
        """Mark a zone as invalidated"""
        
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                
                cursor.execute('''
                    UPDATE zones 
                    SET is_active = 0, invalidated_at = ?
                    WHERE id = ?
                ''', (datetime.now().isoformat(), zone_id))
                
                conn.commit()
                logger.info(f"Zone {zone_id} invalidated: {reason}")
                return cursor.rowcount > 0
                
        except Exception as e:
            logger.error(f"Error invalidating zone {zone_id}: {e}")
            return False
    
    def cleanup_old_data(self, days_to_keep: int = 90):
        """Clean up old data to maintain database performance"""
        
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                
                cutoff_date = datetime.now().strftime('%Y-%m-%d')
                
                # Clean up old closed trades
                cursor.execute('''
                    DELETE FROM trades 
                    WHERE status = 'closed' 
                    AND exit_time < datetime('now', '-{} days')
                '''.format(days_to_keep))
                
                deleted_trades = cursor.rowcount
                
                # Clean up old inactive zones
                cursor.execute('''
                    DELETE FROM zones 
                    WHERE is_active = 0 
                    AND invalidated_at < datetime('now', '-{} days')
                '''.format(days_to_keep))
                
                deleted_zones = cursor.rowcount
                
                conn.commit()
                logger.info(f"Cleaned up {deleted_trades} trades and {deleted_zones} zones")
                
        except Exception as e:
            logger.error(f"Error cleaning up old data: {e}")

# Global database instance
db = DatabaseManager()

# Convenience functions
def save_zone(zone) -> bool:
    """Save zone to database"""
    return db.save_zone(zone)

def save_signal(signal) -> bool:
    """Save signal to database"""
    return db.save_signal(signal)

def save_trade(trade: Dict) -> bool:
    """Save trade to database"""
    return db.save_trade(trade)

def get_open_trades() -> List[Dict]:
    """Get open trades"""
    return db.get_open_trades()

def get_trading_statistics(days: int = 30) -> Dict:
    """Get trading statistics"""
    return db.get_trading_statistics(days)

def update_trade_status(trade_id: str, status: str, exit_price: Optional[float] = None,
                       profit_loss: Optional[float] = None, close_reason: Optional[str] = None) -> bool:
    """Update trade status"""
    return db.update_trade_status(trade_id, status, exit_price, profit_loss, close_reason)