"""
Supply & Demand Zones Detection Module
Implements pure S&D zone identification with rally-base-rally and drop-base-drop patterns
"""

import pandas as pd
import numpy as np
from datetime import datetime
from typing import List, Dict, Tuple, Optional
from dataclasses import dataclass
import logging

from config import config
from data import get_ohlc_data, calculate_atr

logger = logging.getLogger(__name__)

@dataclass
class Zone:
    """Supply/Demand zone data structure"""
    id: str
    zone_type: str  # "supply" or "demand"
    strength: str   # "major" or "minor"
    low: float
    high: float
    created_at: datetime
    tested_count: int = 0
    is_fresh: bool = True
    base_candles: Optional[List[int]] = None  # Indices of base candles
    departure_strength: float = 0.0  # ATR multiple of departure
    
    def __post_init__(self):
        if self.base_candles is None:
            self.base_candles = []
    
    def overlaps_with(self, other_zone: 'Zone') -> bool:
        """Check if this zone overlaps with another zone"""
        return not (self.high < other_zone.low or self.low > other_zone.high)
    
    def contains_price(self, price: float) -> bool:
        """Check if price is within zone bounds"""
        return self.low <= price <= self.high
    
    def to_dict(self) -> Dict:
        """Convert zone to dictionary for storage/display"""
        return {
            'id': self.id,
            'type': self.zone_type,
            'strength': self.strength,
            'low': self.low,
            'high': self.high,
            'created_at': self.created_at.isoformat(),
            'tested_count': self.tested_count,
            'is_fresh': self.is_fresh,
            'base_candles': self.base_candles,
            'departure_strength': self.departure_strength
        }

class ZoneDetector:
    """Main zone detection engine"""
    
    def __init__(self):
        self.config = config.trading
        self.zones: List[Zone] = []
        
    def detect_zones(self, timeframe: Optional[str] = None) -> List[Zone]:
        """
        Detect all Supply & Demand zones
        
        Args:
            timeframe: Timeframe to analyze (default: config zone timeframe)
            
        Returns:
            List of detected zones
        """
        if timeframe is None:
            timeframe = self.config.TIMEFRAME_ZONE
            
        try:
            # Get OHLC data
            data = get_ohlc_data(timeframe, self.config.LOOKBACK_CANDLES)
            
            if len(data) < 50:  # Need minimum data for analysis
                logger.warning("Insufficient data for zone detection")
                return []
            
            # Calculate ATR for zone validation
            atr = calculate_atr(data, self.config.ATR_PERIOD)
            
            # Detect bases (accumulation/distribution areas)
            bases = self._detect_bases(data)
            
            # Convert bases to zones based on patterns
            new_zones = []
            
            for base in bases:
                zone = self._analyze_base_pattern(data, base, atr)
                if zone:
                    new_zones.append(zone)
            
            # Merge overlapping zones
            merged_zones = self._merge_overlapping_zones(new_zones)
            
            # Update existing zones list
            self.zones = merged_zones
            
            logger.info(f"Detected {len(self.zones)} zones ({sum(1 for z in self.zones if z.strength == 'major')} major)")
            
            return self.zones
            
        except Exception as e:
            logger.error(f"Error in zone detection: {e}")
            return []
    
    def _detect_bases(self, data: pd.DataFrame) -> List[Dict]:
        """
        Detect base areas (consecutive small candles with low wick overlap)
        
        Returns:
            List of base dictionaries with start/end indices and price levels
        """
        bases = []
        data_array = data.values  # Convert to numpy for faster processing
        
        # Calculate candle properties
        candle_ranges = data['high'] - data['low']
        candle_bodies = abs(data['close'] - data['open'])
        body_ratios = candle_bodies / candle_ranges
        
        i = 0
        while i < len(data) - 3:  # Need at least 3 candles for a base
            
            # Check if current candle qualifies as base candle
            if body_ratios.iloc[i] <= self.config.BODY_TO_RANGE_RATIO:
                
                # Try to extend the base
                base_start = i
                base_end = i
                
                # Extend forward while candles qualify
                j = i + 1
                while j < len(data) and body_ratios.iloc[j] <= self.config.BODY_TO_RANGE_RATIO:
                    base_end = j
                    j += 1
                
                # Check if base is long enough (minimum 2 candles)
                if base_end - base_start >= 1:
                    
                    # Calculate base boundaries
                    base_data = data.iloc[base_start:base_end+1]
                    base_low = base_data['low'].min()
                    base_high = base_data['high'].max()
                    
                    # Check for wick overlap (low noise requirement)
                    if self._has_good_wick_overlap(base_data):
                        
                        bases.append({
                            'start_idx': base_start,
                            'end_idx': base_end,
                            'low': base_low,
                            'high': base_high,
                            'candle_count': base_end - base_start + 1
                        })
                
                i = base_end + 1
            else:
                i += 1
        
        return bases
    
    def _has_good_wick_overlap(self, base_data: pd.DataFrame) -> bool:
        """Check if base has good wick overlap (low noise)"""
        
        if len(base_data) < 2:
            return False
        
        # Calculate average wick sizes
        upper_wicks = base_data['high'] - base_data[['open', 'close']].max(axis=1)
        lower_wicks = base_data[['open', 'close']].min(axis=1) - base_data['low']
        
        avg_upper_wick = upper_wicks.mean()
        avg_lower_wick = lower_wicks.mean()
        avg_range = (base_data['high'] - base_data['low']).mean()
        
        # Wicks should be relatively small compared to range
        max_wick_ratio = 0.6  # Max 60% of range can be wicks
        
        return (avg_upper_wick + avg_lower_wick) / avg_range < max_wick_ratio
    
    def _analyze_base_pattern(self, data: pd.DataFrame, base: Dict, atr: pd.Series) -> Optional[Zone]:
        """
        Analyze base pattern to determine if it forms a valid S/D zone
        
        Patterns:
        - Demand: rally-base-rally or drop-base-rally
        - Supply: drop-base-drop or rally-base-drop
        """
        
        base_start = base['start_idx']
        base_end = base['end_idx']
        
        # Need enough data before and after base
        if base_start < 10 or base_end >= len(data) - 10:
            return None
        
        # Analyze price action before base (arrival)
        before_start = max(0, base_start - 10)
        before_data = data.iloc[before_start:base_start]
        
        # Analyze price action after base (departure)
        after_end = min(len(data), base_end + 1 + self.config.ZONE_DEPARTURE_MAX_CANDLES)
        after_data = data.iloc[base_end + 1:after_end]
        
        if len(before_data) < 3 or len(after_data) < 2:
            return None
        
        # Calculate movements
        arrival_move = self._calculate_move_strength(before_data)
        departure_move = self._calculate_move_strength(after_data)
        
        # Get ATR at base for validation
        base_atr = atr.iloc[base_end]
        if pd.isna(base_atr) or base_atr <= 0:
            return None
        
        # Determine zone type and validate pattern
        zone_type = None
        zone_strength = "minor"
        
        # Check for demand patterns
        if self._is_rally(arrival_move) and self._is_rally(departure_move):
            # Rally-Base-Rally = Demand
            zone_type = "demand"
        elif self._is_drop(arrival_move) and self._is_rally(departure_move):
            # Drop-Base-Rally = Demand  
            zone_type = "demand"
        # Check for supply patterns
        elif self._is_drop(arrival_move) and self._is_drop(departure_move):
            # Drop-Base-Drop = Supply
            zone_type = "supply"
        elif self._is_rally(arrival_move) and self._is_drop(departure_move):
            # Rally-Base-Drop = Supply
            zone_type = "supply"
        
        if zone_type is None:
            return None
        
        # Validate departure strength
        departure_strength_atr = abs(departure_move['price_change']) / base_atr
        
        if departure_strength_atr < self.config.ZONE_DEPARTURE_ATR_MULTIPLIER:
            return None
        
        # Check for impulsive departure (major zone criteria)
        impulsive_candles = self._count_impulsive_candles(after_data, base_atr)
        
        if (impulsive_candles >= self.config.MIN_IMPULSIVE_CANDLES or 
            departure_strength_atr >= 2.0):  # Very strong departure
            zone_strength = "major"
        
        # Create zone
        zone_id = f"{zone_type}_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{base_start}"
        
        zone = Zone(
            id=zone_id,
            zone_type=zone_type,
            strength=zone_strength,
            low=base['low'],
            high=base['high'],
            created_at=datetime.now(),
            tested_count=0,
            is_fresh=True,
            base_candles=list(range(base_start, base_end + 1)),
            departure_strength=departure_strength_atr
        )
        
        return zone
    
    def _calculate_move_strength(self, data: pd.DataFrame) -> Dict:
        """Calculate the strength and direction of a price move"""
        
        if len(data) == 0:
            return {'direction': 'none', 'price_change': 0, 'strength': 0}
        
        start_price = data['close'].iloc[0]
        end_price = data['close'].iloc[-1]
        price_change = end_price - start_price
        
        # Calculate move strength (considering wicks)
        if price_change > 0:
            # Bullish move - use highest high
            strength = data['high'].max() - start_price
            direction = 'up'
        else:
            # Bearish move - use lowest low  
            strength = start_price - data['low'].min()
            direction = 'down'
        
        return {
            'direction': direction,
            'price_change': price_change,
            'strength': abs(strength)
        }
    
    def _is_rally(self, move: Dict) -> bool:
        """Check if move qualifies as a rally"""
        return move['direction'] == 'up' and move['strength'] > 0
    
    def _is_drop(self, move: Dict) -> bool:
        """Check if move qualifies as a drop"""
        return move['direction'] == 'down' and move['strength'] > 0
    
    def _count_impulsive_candles(self, data: pd.DataFrame, base_atr: float) -> int:
        """Count impulsive candles in departure move"""
        
        impulsive_count = 0
        
        for idx, row in data.iterrows():
            candle_range = row['high'] - row['low']
            
            # Candle is impulsive if range >= 1.5 * ATR
            if candle_range >= 1.5 * base_atr:
                impulsive_count += 1
        
        return impulsive_count
    
    def _merge_overlapping_zones(self, zones: List[Zone]) -> List[Zone]:
        """Merge overlapping zones, keeping the stronger one"""
        
        if len(zones) <= 1:
            return zones
        
        # Sort zones by creation time
        zones.sort(key=lambda z: z.created_at)
        
        merged = []
        
        for zone in zones:
            merged_with_existing = False
            
            for i, existing_zone in enumerate(merged):
                if zone.overlaps_with(existing_zone):
                    # Merge zones - keep the stronger one
                    if zone.strength == "major" and existing_zone.strength == "minor":
                        # Replace with stronger zone
                        merged[i] = zone
                    elif zone.strength == existing_zone.strength:
                        # Same strength - keep the one with better departure
                        if zone.departure_strength > existing_zone.departure_strength:
                            merged[i] = zone
                    # If existing is stronger, keep it (no action needed)
                    
                    merged_with_existing = True
                    break
            
            if not merged_with_existing:
                merged.append(zone)
        
        return merged
    
    def get_zones_near_price(self, price: float, tolerance_atr: float = 0.1) -> List[Zone]:
        """Get zones near the specified price"""
        
        near_zones = []
        
        for zone in self.zones:
            # Check if price is within zone or very close
            if zone.contains_price(price):
                near_zones.append(zone)
            else:
                # Check if price is within tolerance of zone boundaries
                distance_to_zone = min(
                    abs(price - zone.low),
                    abs(price - zone.high)
                )
                
                if distance_to_zone <= tolerance_atr:
                    near_zones.append(zone)
        
        return near_zones
    
    def mark_zone_tested(self, zone_id: str):
        """Mark a zone as tested (reduces freshness)"""
        
        for zone in self.zones:
            if zone.id == zone_id:
                zone.tested_count += 1
                if zone.tested_count >= 1:
                    zone.is_fresh = False
                break
    
    def get_zone_by_id(self, zone_id: str) -> Optional[Zone]:
        """Get zone by ID"""
        
        for zone in self.zones:
            if zone.id == zone_id:
                return zone
        return None
    
    def remove_invalid_zones(self, current_price: float):
        """Remove zones that have been invalidated by price action"""
        
        valid_zones = []
        
        for zone in self.zones:
            # Zone is invalid if price has strongly broken through it
            if zone.zone_type == "supply" and current_price > zone.high * 1.002:  # 0.2% buffer
                logger.info(f"Removing invalidated supply zone {zone.id}")
                continue
            elif zone.zone_type == "demand" and current_price < zone.low * 0.998:  # 0.2% buffer
                logger.info(f"Removing invalidated demand zone {zone.id}")
                continue
            
            valid_zones.append(zone)
        
        self.zones = valid_zones

# Global zone detector instance
zone_detector = ZoneDetector()

def detect_zones(timeframe: Optional[str] = None) -> List[Zone]:
    """Convenience function to detect zones"""
    return zone_detector.detect_zones(timeframe)

def get_zones_near_price(price: float, tolerance_atr: float = 0.1) -> List[Zone]:
    """Convenience function to get zones near price"""
    return zone_detector.get_zones_near_price(price, tolerance_atr)

def get_all_zones() -> List[Zone]:
    """Get all detected zones"""
    return zone_detector.zones

def mark_zone_tested(zone_id: str):
    """Convenience function to mark zone as tested"""
    return zone_detector.mark_zone_tested(zone_id)

def get_zone_by_id(zone_id: str) -> Optional[Zone]:
    """Convenience function to get zone by ID"""
    return zone_detector.get_zone_by_id(zone_id)