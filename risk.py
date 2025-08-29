"""
Risk Management Module
Handles position sizing, trade validation, and portfolio risk management
"""

import logging
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass

from config import config
from signals import Signal

logger = logging.getLogger(__name__)

@dataclass
class RiskMetrics:
    """Risk metrics for a trade or portfolio"""
    risk_amount: float
    position_size: float
    risk_percentage: float
    max_loss_amount: float
    current_drawdown: float
    daily_loss: float

@dataclass
class PositionSize:
    """Position sizing calculation result"""
    lots: float
    units: int
    risk_amount: float
    risk_percentage: float
    is_valid: bool
    reason: str = ""

class RiskManager:
    """Main risk management engine"""
    
    def __init__(self):
        self.config = config.trading
        self.mt5_config = config.mt5
        self.daily_loss_tracking = {}
        
    def calculate_position_size(self, signal: Signal, account_balance: float) -> PositionSize:
        """
        Calculate appropriate position size for a signal
        
        Args:
            signal: Trading signal with entry and stop loss
            account_balance: Current account balance
            
        Returns:
            PositionSize object with calculated values
        """
        
        try:
            # Calculate risk per trade in currency terms
            risk_amount = account_balance * (self.config.RISK_PER_TRADE / 100)
            
            # Calculate distance to stop loss
            stop_distance = abs(signal.entry_price - signal.stop_loss)
            
            if stop_distance <= 0:
                return PositionSize(0, 0, 0, 0, False, "Invalid stop loss distance")
            
            # For XAUUSD, calculate position size
            # 1 lot = 100 oz, pip value varies with price
            
            # Calculate pip value for XAUUSD
            # XAUUSD pip = 0.01, pip value = (0.01 / signal.entry_price) * 100 * account_base
            # Simplified: for USD account, pip value ≈ 1 when trading 1 lot
            
            # Convert stop distance to pips (XAUUSD: 1 pip = 0.01)
            stop_distance_pips = stop_distance / 0.01
            
            # Calculate lot size
            # Risk amount = Lot size × Stop distance in pips × Pip value
            # Lot size = Risk amount / (Stop distance in pips × Pip value)
            
            pip_value_per_lot = 1.0  # Simplified for USD account
            lots = risk_amount / (stop_distance_pips * pip_value_per_lot)
            
            # Apply lot size limits
            lots = max(self.mt5_config.LOT_SIZE, lots)  # Minimum lot size
            lots = min(self.mt5_config.MAX_LOT_SIZE, lots)  # Maximum lot size
            
            # Round to valid lot sizes (typically 0.01 increments)
            lots = round(lots, 2)
            
            # Calculate actual risk with rounded lot size
            actual_risk = lots * stop_distance_pips * pip_value_per_lot
            actual_risk_percentage = (actual_risk / account_balance) * 100
            
            # Validate position size
            if lots <= 0:
                return PositionSize(0, 0, 0, 0, False, "Calculated lot size too small")
            
            if actual_risk_percentage > self.config.RISK_PER_TRADE * 1.5:
                return PositionSize(0, 0, 0, 0, False, "Risk exceeds maximum allowed")
            
            # Calculate units (for display)
            units = int(lots * 100)  # 1 lot = 100 oz for gold
            
            return PositionSize(
                lots=lots,
                units=units,
                risk_amount=actual_risk,
                risk_percentage=actual_risk_percentage,
                is_valid=True,
                reason="Position size calculated successfully"
            )
            
        except Exception as e:
            logger.error(f"Error calculating position size: {e}")
            return PositionSize(0, 0, 0, 0, False, f"Calculation error: {e}")
    
    def validate_new_trade(self, signal: Signal, account_balance: float, 
                          open_trades: List[Dict]) -> Tuple[bool, str]:
        """
        Validate if a new trade can be opened
        
        Args:
            signal: Trading signal to validate
            account_balance: Current account balance
            open_trades: List of currently open trades
            
        Returns:
            Tuple of (is_valid, reason)
        """
        
        # Check daily loss limit
        today = datetime.now().date()
        daily_loss = self.get_daily_loss(today)
        max_daily_loss = account_balance * (self.config.MAX_DAILY_LOSS / 100)
        
        if daily_loss >= max_daily_loss:
            return False, f"Daily loss limit reached: {daily_loss:.2f}"
        
        # Check maximum concurrent trades
        if len(open_trades) >= self.config.MAX_CONCURRENT_TRADES:
            return False, f"Maximum concurrent trades reached: {len(open_trades)}"
        
        # Check if zone already has open trades
        zone_trades = [t for t in open_trades if t.get('zone_id') == signal.zone_id]
        if zone_trades:
            return False, f"Zone {signal.zone_id} already has open trades"
        
        # Validate position size
        position_size = self.calculate_position_size(signal, account_balance)
        if not position_size.is_valid:
            return False, f"Invalid position size: {position_size.reason}"
        
        # Check market hours
        if not self._is_market_open():
            return False, "Market is closed"
        
        # Check if signal is too old
        signal_age = datetime.now() - signal.timestamp
        if signal_age.total_seconds() > 300:  # 5 minutes
            return False, "Signal is too old"
        
        return True, "Trade validation passed"
    
    def calculate_trade_metrics(self, signal: Signal, account_balance: float) -> RiskMetrics:
        """Calculate detailed risk metrics for a trade"""
        
        position_size = self.calculate_position_size(signal, account_balance)
        
        risk_amount = position_size.risk_amount
        risk_percentage = position_size.risk_percentage
        
        # Calculate maximum potential loss (if all TPs fail)
        max_loss_amount = risk_amount
        
        # Current drawdown (would need actual account data)
        current_drawdown = 0.0  # Placeholder
        
        # Daily loss so far
        today = datetime.now().date()
        daily_loss = self.get_daily_loss(today)
        
        return RiskMetrics(
            risk_amount=risk_amount,
            position_size=position_size.lots,
            risk_percentage=risk_percentage,
            max_loss_amount=max_loss_amount,
            current_drawdown=current_drawdown,
            daily_loss=daily_loss
        )
    
    def update_daily_loss(self, trade_result: Dict):
        """Update daily loss tracking"""
        
        trade_date = datetime.fromisoformat(trade_result['close_time']).date()
        
        if trade_date not in self.daily_loss_tracking:
            self.daily_loss_tracking[trade_date] = 0.0
        
        # Add loss (negative profit) to daily tracking
        if trade_result['profit'] < 0:
            self.daily_loss_tracking[trade_date] += abs(trade_result['profit'])
    
    def get_daily_loss(self, date) -> float:
        """Get daily loss for specified date"""
        return self.daily_loss_tracking.get(date, 0.0)
    
    def should_stop_trading(self, account_balance: float) -> Tuple[bool, str]:
        """Check if trading should be stopped due to risk limits"""
        
        today = datetime.now().date()
        daily_loss = self.get_daily_loss(today)
        max_daily_loss = account_balance * (self.config.MAX_DAILY_LOSS / 100)
        
        if daily_loss >= max_daily_loss:
            return True, f"Daily loss limit reached: {daily_loss:.2f}/{max_daily_loss:.2f}"
        
        return False, "Trading can continue"
    
    def _is_market_open(self) -> bool:
        """Check if forex market is open"""
        now = datetime.now()
        
        # Forex market is closed on weekends
        if now.weekday() >= 5:  # Saturday = 5, Sunday = 6
            return False
        
        # Additional checks can be added for holidays, etc.
        return True
    
    def calculate_risk_reward_ratio(self, entry: float, stop_loss: float, take_profit: float) -> float:
        """Calculate risk-reward ratio for a trade"""
        
        risk = abs(entry - stop_loss)
        reward = abs(take_profit - entry)
        
        if risk <= 0:
            return 0.0
        
        return reward / risk
    
    def generate_position_summary(self, signal: Signal, account_balance: float) -> Dict:
        """Generate a comprehensive position summary"""
        
        position_size = self.calculate_position_size(signal, account_balance)
        risk_metrics = self.calculate_trade_metrics(signal, account_balance)
        
        # Calculate R:R ratios for all take profits
        rr_ratios = []
        for tp in signal.take_profits:
            rr = self.calculate_risk_reward_ratio(signal.entry_price, signal.stop_loss, tp)
            rr_ratios.append(rr)
        
        return {
            'signal_id': signal.id,
            'zone_id': signal.zone_id,
            'signal_type': signal.signal_type,
            'confidence': signal.confidence,
            'entry_price': signal.entry_price,
            'stop_loss': signal.stop_loss,
            'take_profits': signal.take_profits,
            'position_size': {
                'lots': position_size.lots,
                'units': position_size.units,
                'is_valid': position_size.is_valid
            },
            'risk_metrics': {
                'risk_amount': risk_metrics.risk_amount,
                'risk_percentage': risk_metrics.risk_percentage,
                'max_loss': risk_metrics.max_loss_amount
            },
            'risk_reward_ratios': rr_ratios,
            'zone_info': {
                'type': signal.zone.zone_type,
                'strength': signal.zone.strength,
                'is_fresh': signal.zone.is_fresh,
                'tested_count': signal.zone.tested_count
            }
        }

class TradeManager:
    """Manages individual trade lifecycle"""
    
    def __init__(self):
        self.config = config.trading
    
    def create_trade_orders(self, signal: Signal, position_size: PositionSize) -> List[Dict]:
        """
        Create three staggered trade orders for a signal
        
        Returns:
            List of trade order dictionaries
        """
        
        if not position_size.is_valid:
            return []
        
        orders = []
        
        # Split position into three equal parts
        lot_per_trade = round(position_size.lots / 3, 2)
        
        # Ensure minimum lot size
        if lot_per_trade < config.mt5.LOT_SIZE:
            lot_per_trade = config.mt5.LOT_SIZE
        
        for i, tp in enumerate(signal.take_profits):
            order = {
                'trade_id': f"{signal.id}_trade_{i+1}",
                'signal_id': signal.id,
                'zone_id': signal.zone_id,
                'trade_number': i + 1,
                'order_type': 'buy' if signal.signal_type == 'buy' else 'sell',
                'entry_price': signal.entry_price,
                'stop_loss': signal.stop_loss,
                'take_profit': tp,
                'lot_size': lot_per_trade,
                'magic_number': config.mt5.MAGIC_NUMBER,
                'timestamp': signal.timestamp,
                'status': 'pending'
            }
            orders.append(order)
        
        return orders
    
    def should_invalidate_trade(self, trade: Dict, current_candle: Dict, zone) -> bool:
        """Check if trade should be invalidated due to zone violation"""
        
        candle_close = current_candle['close']
        
        # Trade is invalidated if candle body closes through zone against position
        if trade['order_type'] == 'buy':
            # For buy trades, invalidate if close goes below demand zone
            return candle_close < zone.low
        else:
            # For sell trades, invalidate if close goes above supply zone
            return candle_close > zone.high

# Global risk manager instance
risk_manager = RiskManager()
trade_manager = TradeManager()

def calculate_position_size(signal: Signal, account_balance: float) -> PositionSize:
    """Convenience function to calculate position size"""
    return risk_manager.calculate_position_size(signal, account_balance)

def validate_new_trade(signal: Signal, account_balance: float, open_trades: List[Dict]) -> Tuple[bool, str]:
    """Convenience function to validate new trade"""
    return risk_manager.validate_new_trade(signal, account_balance, open_trades)

def generate_position_summary(signal: Signal, account_balance: float) -> Dict:
    """Convenience function to generate position summary"""
    return risk_manager.generate_position_summary(signal, account_balance)