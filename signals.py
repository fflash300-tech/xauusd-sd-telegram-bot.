"""
Entry Signals Module
Handles entry confirmation when price returns to Supply & Demand zones
"""

import pandas as pd
import numpy as np
from datetime import datetime
from typing import List, Dict, Optional, Tuple
from dataclasses import dataclass
import logging

from config import config
from data import get_ohlc_data, calculate_atr, calculate_adx
from zones import Zone, get_zones_near_price

logger = logging.getLogger(__name__)

@dataclass
class Signal:
    """Trading signal data structure"""
    id: str
    zone_id: str
    signal_type: str  # "buy" or "sell"
    entry_price: float
    stop_loss: float
    take_profits: List[float]  # [TP1, TP2, TP3]
    confidence: str  # "high", "medium", "low"
    confirmation_type: str  # "engulfing", "momentum", "rejection"
    timestamp: datetime
    zone: Zone
    risk_reward_ratios: List[float]  # [RR1, RR2, RR3]
    
    def to_dict(self) -> Dict:
        """Convert signal to dictionary"""
        return {
            'id': self.id,
            'zone_id': self.zone_id,
            'type': self.signal_type,
            'entry_price': self.entry_price,
            'stop_loss': self.stop_loss,
            'take_profits': self.take_profits,
            'confidence': self.confidence,
            'confirmation_type': self.confirmation_type,
            'timestamp': self.timestamp.isoformat(),
            'zone_strength': self.zone.strength,
            'risk_reward_ratios': self.risk_reward_ratios
        }

class SignalGenerator:
    """Main signal generation engine"""
    
    def __init__(self):
        self.config = config.trading
        
    def scan_for_signals(self) -> List[Signal]:
        """
        Scan for entry signals when price approaches zones
        
        Returns:
            List of valid trading signals
        """
        signals = []
        
        try:
            # Get current price data for entry timeframe
            entry_data = get_ohlc_data(self.config.TIMEFRAME_ENTRY, 100)  # Last 100 candles
            zone_data = get_ohlc_data(self.config.TIMEFRAME_ZONE, 50)    # For ATR calculation
            
            if len(entry_data) < 10 or len(zone_data) < 20:
                logger.warning("Insufficient data for signal generation")
                return []
            
            current_price = entry_data['close'].iloc[-1]
            
            # Get zones near current price
            atr_15m = calculate_atr(zone_data, self.config.ATR_PERIOD).iloc[-1]
            zones_near_price = get_zones_near_price(current_price, atr_15m * 0.5)
            
            if not zones_near_price:
                return []
            
            # Check each zone for entry signals
            for zone in zones_near_price:
                signal = self._check_zone_for_signal(entry_data, zone_data, zone, current_price)
                if signal:
                    signals.append(signal)
            
            logger.info(f"Generated {len(signals)} signals")
            return signals
            
        except Exception as e:
            logger.error(f"Error scanning for signals: {e}")
            return []
    
    def _check_zone_for_signal(self, entry_data: pd.DataFrame, zone_data: pd.DataFrame, 
                              zone: Zone, current_price: float) -> Optional[Signal]:
        """Check if a specific zone generates a valid entry signal"""
        
        # Don't trade zones that have been tested too many times
        if zone.tested_count >= 2:
            return None
        
        # Check if price is actually in the zone
        if not zone.contains_price(current_price):
            return None
        
        # Get recent candles for confirmation analysis
        recent_candles = entry_data.tail(5)  # Last 5 candles on entry timeframe
        
        if len(recent_candles) < 3:
            return None
        
        # Calculate ATR for confirmation thresholds
        atr_5m = calculate_atr(entry_data, self.config.ATR_PERIOD).iloc[-1]
        atr_15m = calculate_atr(zone_data, self.config.ATR_PERIOD).iloc[-1]
        
        if pd.isna(atr_5m) or pd.isna(atr_15m) or atr_5m <= 0 or atr_15m <= 0:
            return None
        
        # Check for entry confirmations
        confirmations = self._check_confirmations(recent_candles, zone, atr_5m)
        
        if not confirmations:
            return None
        
        # Apply ADX filter if enabled
        if self.config.USE_ADX_FILTER:
            adx = calculate_adx(zone_data, self.config.ADX_PERIOD).iloc[-1]
            if pd.isna(adx) or adx < self.config.ADX_THRESHOLD:
                logger.debug(f"ADX filter failed: {adx}")
                return None
        
        # Determine signal direction
        signal_type = "buy" if zone.zone_type == "demand" else "sell"
        
        # Calculate entry, stop loss, and take profit levels
        entry_price = current_price
        stop_loss = self._calculate_stop_loss(zone, atr_15m, signal_type)
        take_profits = self._calculate_take_profits(entry_price, stop_loss, signal_type, zone_data)
        
        # Calculate risk-reward ratios
        risk = abs(entry_price - stop_loss)
        risk_reward_ratios = [abs(tp - entry_price) / risk for tp in take_profits]
        
        # Determine confidence level
        confidence = self._determine_confidence(zone, confirmations, risk_reward_ratios)
        
        # Create signal
        signal_id = f"signal_{zone.id}_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        
        signal = Signal(
            id=signal_id,
            zone_id=zone.id,
            signal_type=signal_type,
            entry_price=entry_price,
            stop_loss=stop_loss,
            take_profits=take_profits,
            confidence=confidence,
            confirmation_type=confirmations[0],  # Primary confirmation
            timestamp=datetime.now(),
            zone=zone,
            risk_reward_ratios=risk_reward_ratios
        )
        
        return signal
    
    def _check_confirmations(self, candles: pd.DataFrame, zone: Zone, atr: float) -> List[str]:
        """Check for entry confirmation patterns"""
        
        confirmations = []
        
        if len(candles) < 2:
            return confirmations
        
        last_candle = candles.iloc[-1]
        prev_candle = candles.iloc[-2]
        
        # 1. Check for engulfing patterns
        if self._is_engulfing_pattern(prev_candle, last_candle, zone.zone_type):
            confirmations.append("engulfing")
        
        # 2. Check for strong momentum candle
        if self._is_momentum_candle(last_candle, atr):
            confirmations.append("momentum")
        
        # 3. Check for rejection wick
        if self._is_rejection_wick(last_candle, zone):
            confirmations.append("rejection")
        
        # 4. Check for pin bar/hammer patterns
        if self._is_pin_bar(last_candle, zone.zone_type):
            confirmations.append("pin_bar")
        
        return confirmations
    
    def _is_engulfing_pattern(self, prev_candle: pd.Series, curr_candle: pd.Series, 
                             zone_type: str) -> bool:
        """Check for bullish/bearish engulfing pattern"""
        
        prev_open, prev_close = prev_candle['open'], prev_candle['close']
        curr_open, curr_close = curr_candle['open'], curr_candle['close']
        
        if zone_type == "demand":
            # Bullish engulfing: prev red, curr green and engulfs prev body
            return (prev_close < prev_open and  # Previous candle bearish
                   curr_close > curr_open and   # Current candle bullish
                   curr_open <= prev_close and  # Current opens below prev close
                   curr_close >= prev_open)     # Current closes above prev open
        else:
            # Bearish engulfing: prev green, curr red and engulfs prev body
            return (prev_close > prev_open and  # Previous candle bullish
                   curr_close < curr_open and   # Current candle bearish
                   curr_open >= prev_close and  # Current opens above prev close
                   curr_close <= prev_open)     # Current closes below prev open
    
    def _is_momentum_candle(self, candle: pd.Series, atr: float) -> bool:
        """Check if candle shows strong momentum"""
        
        candle_high = float(candle['high'])
        candle_low = float(candle['low'])
        candle_open = float(candle['open'])
        candle_close = float(candle['close'])
        
        candle_range = candle_high - candle_low
        body_size = abs(candle_close - candle_open)
        
        # Strong momentum: range >= 1.0 * ATR and strong body
        range_condition = candle_range >= self.config.CONFIRMATION_ATR_MULTIPLIER * atr
        body_condition = body_size >= 0.6 * candle_range  # Body is at least 60% of range
        
        return bool(range_condition and body_condition)
    
    def _is_rejection_wick(self, candle: pd.Series, zone: Zone) -> bool:
        """Check for rejection wick in zone direction"""
        
        candle_range = float(candle['high']) - float(candle['low'])
        
        if zone.zone_type == "demand":
            # For demand zone, look for lower wick rejection
            candle_open = float(candle['open'])
            candle_close = float(candle['close'])
            candle_low = float(candle['low'])
            lower_wick = min(candle_open, candle_close) - candle_low
            return lower_wick >= self.config.REJECTION_WICK_RATIO * candle_range
        else:
            # For supply zone, look for upper wick rejection
            candle_open = float(candle['open'])
            candle_close = float(candle['close'])
            candle_high = float(candle['high'])
            upper_wick = candle_high - max(candle_open, candle_close)
            return upper_wick >= self.config.REJECTION_WICK_RATIO * candle_range
    
    def _is_pin_bar(self, candle: pd.Series, zone_type: str) -> bool:
        """Check for pin bar/hammer pattern"""
        
        candle_high = float(candle['high'])
        candle_low = float(candle['low'])
        candle_open = float(candle['open'])
        candle_close = float(candle['close'])
        
        candle_range = candle_high - candle_low
        body_size = abs(candle_close - candle_open)
        
        # Pin bar has small body and long wick
        if body_size > 0.3 * candle_range:  # Body too large
            return False
        
        if zone_type == "demand":
            # Hammer: long lower wick, small upper wick
            lower_wick = min(candle_open, candle_close) - candle_low
            upper_wick = candle_high - max(candle_open, candle_close)
            return (lower_wick >= 0.6 * candle_range and 
                   upper_wick <= 0.2 * candle_range)
        else:
            # Shooting star: long upper wick, small lower wick
            lower_wick = min(candle_open, candle_close) - candle_low
            upper_wick = candle_high - max(candle_open, candle_close)
            return (upper_wick >= 0.6 * candle_range and 
                   lower_wick <= 0.2 * candle_range)
    
    def _calculate_stop_loss(self, zone: Zone, atr: float, signal_type: str) -> float:
        """Calculate stop loss level"""
        
        buffer = self.config.STOP_LOSS_BUFFER_MULTIPLIER * atr
        
        if signal_type == "buy":
            # Stop loss below demand zone
            return zone.low - buffer
        else:
            # Stop loss above supply zone
            return zone.high + buffer
    
    def _calculate_take_profits(self, entry: float, stop_loss: float, signal_type: str, 
                               zone_data: pd.DataFrame) -> List[float]:
        """Calculate take profit levels"""
        
        risk = abs(entry - stop_loss)
        take_profits = []
        
        # TP1 and TP2 based on fixed R:R ratios
        if signal_type == "buy":
            tp1 = entry + (risk * self.config.TP1_RR)
            tp2 = entry + (risk * self.config.TP2_RR)
        else:
            tp1 = entry - (risk * self.config.TP1_RR)
            tp2 = entry - (risk * self.config.TP2_RR)
        
        take_profits.extend([tp1, tp2])
        
        # TP3: Nearest opposite zone with safety buffer
        tp3 = self._find_nearest_opposite_zone_tp(entry, signal_type, zone_data)
        if tp3 is None:
            # Fallback to 4:1 R:R if no opposite zone found
            if signal_type == "buy":
                tp3 = entry + (risk * 4.0)
            else:
                tp3 = entry - (risk * 4.0)
        
        take_profits.append(tp3)
        
        return take_profits
    
    def _find_nearest_opposite_zone_tp(self, entry: float, signal_type: str, 
                                      zone_data: pd.DataFrame) -> Optional[float]:
        """Find nearest opposite zone for TP3"""
        
        # This is a simplified implementation
        # In a full implementation, you would scan for opposite zones
        
        # For now, use a multiple of ATR as proxy
        atr = calculate_atr(zone_data, self.config.ATR_PERIOD).iloc[-1]
        
        if pd.isna(atr) or atr <= 0:
            return None
        
        # Use 5-8 ATR as typical zone spacing
        zone_distance = atr * 6
        
        if signal_type == "buy":
            return entry + zone_distance
        else:
            return entry - zone_distance
    
    def _determine_confidence(self, zone: Zone, confirmations: List[str], 
                             risk_rewards: List[float]) -> str:
        """Determine signal confidence level"""
        
        score = 0
        
        # Zone strength
        if zone.strength == "major":
            score += 3
        else:
            score += 1
        
        # Zone freshness
        if zone.is_fresh:
            score += 2
        
        # Number of confirmations
        score += len(confirmations)
        
        # Risk-reward quality
        if len(risk_rewards) >= 2:
            if risk_rewards[0] >= 2.0:  # Good TP1 R:R
                score += 1
            if risk_rewards[1] >= 3.0:  # Good TP2 R:R
                score += 1
        
        # Quality confirmations
        if "engulfing" in confirmations:
            score += 2
        if "momentum" in confirmations:
            score += 1
        
        # Determine confidence
        if score >= 8:
            return "high"
        elif score >= 5:
            return "medium"
        else:
            return "low"
    
    def validate_signal(self, signal: Signal) -> bool:
        """Validate signal before execution"""
        
        # Check minimum risk-reward ratio
        if len(signal.risk_reward_ratios) < 2:
            return False
        
        if signal.risk_reward_ratios[0] < 1.5:  # Minimum 1.5:1 for TP1
            return False
        
        # Check risk amount is reasonable
        risk_amount = abs(signal.entry_price - signal.stop_loss)
        if risk_amount / signal.entry_price > 0.02:  # More than 2% risk
            logger.warning(f"Signal {signal.id} has high risk: {risk_amount/signal.entry_price*100:.1f}%")
            return False
        
        return True

# Global signal generator instance
signal_generator = SignalGenerator()

def scan_for_signals() -> List[Signal]:
    """Convenience function to scan for signals"""
    return signal_generator.scan_for_signals()

def validate_signal(signal: Signal) -> bool:
    """Convenience function to validate signal"""
    return signal_generator.validate_signal(signal)