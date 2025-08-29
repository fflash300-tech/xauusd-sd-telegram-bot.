"""
Data fetching module for XAUUSD trading system
Supports yfinance and MetaTrader 5 data sources
"""

import pandas as pd
import numpy as np
import yfinance as yf
from datetime import datetime, timedelta
from typing import Optional, Tuple
import logging

try:
    import MetaTrader5 as mt5
    MT5_AVAILABLE = True
except ImportError:
    MT5_AVAILABLE = False

from config import config

logger = logging.getLogger(__name__)

class DataFetcher:
    """Main data fetching class"""
    
    def __init__(self):
        self.data_source = config.data.DATA_SOURCE
        self.symbol = config.trading.SYMBOL
        self.yf_symbol = config.data.YF_SYMBOL
        
    def get_ohlc_data(self, timeframe: str, periods: Optional[int] = None) -> pd.DataFrame:
        """
        Get OHLC data for specified timeframe
        
        Args:
            timeframe: '5m', '15m', '1h', etc.
            periods: Number of periods to fetch (if None, uses config default)
            
        Returns:
            DataFrame with OHLC data
        """
        if periods is None:
            periods = config.trading.LOOKBACK_CANDLES
            
        try:
            if self.data_source == "yfinance":
                return self._fetch_yfinance_data(timeframe, periods)
            elif self.data_source == "mt5" and MT5_AVAILABLE:
                return self._fetch_mt5_data(timeframe, periods)
            else:
                raise ValueError(f"Data source '{self.data_source}' not available")
                
        except Exception as e:
            logger.error(f"Error fetching data: {e}")
            raise
    
    def _fetch_yfinance_data(self, timeframe: str, periods: int) -> pd.DataFrame:
        """Fetch data from yfinance"""
        
        # Convert timeframe to yfinance format
        interval_map = {
            "1m": "1m",
            "5m": "5m", 
            "15m": "15m",
            "30m": "30m",
            "1h": "1h",
            "4h": "4h",
            "1d": "1d"
        }
        
        if timeframe not in interval_map:
            raise ValueError(f"Unsupported timeframe: {timeframe}")
        
        interval = interval_map[timeframe]
        
        # Calculate start date based on periods needed
        # Add extra buffer to ensure we have enough data
        multiplier = {"1m": 1, "5m": 5, "15m": 15, "30m": 30, "1h": 60, "4h": 240, "1d": 1440}
        minutes_needed = periods * multiplier[timeframe]
        days_needed = max(1, int(minutes_needed / 1440) + 5)  # Add 5 day buffer
        
        end_date = datetime.now()
        start_date = end_date - timedelta(days=days_needed)
        
        ticker = yf.Ticker(self.yf_symbol)
        
        # Fetch data
        data = ticker.history(
            start=start_date,
            end=end_date,
            interval=interval,
            auto_adjust=True,
            prepost=False,
            repair=True
        )
        
        if data.empty:
            raise ValueError("No data received from yfinance")
        
        # Standardize column names and ensure we have required columns
        data = data.rename(columns={
            'Open': 'open',
            'High': 'high', 
            'Low': 'low',
            'Close': 'close',
            'Volume': 'volume'
        })
        
        # Keep only required columns
        required_columns = ['open', 'high', 'low', 'close', 'volume']
        data = data[required_columns]
        
        # Remove any rows with NaN values
        data = data.dropna()
        
        # Ensure we have enough data
        if len(data) < periods:
            logger.warning(f"Only got {len(data)} candles, requested {periods}")
        
        # Return most recent periods
        result = data.tail(periods).copy()
        return result if isinstance(result, pd.DataFrame) else pd.DataFrame(result)
    
    def _fetch_mt5_data(self, timeframe: str, periods: int) -> pd.DataFrame:
        """Fetch data from MetaTrader 5 - Not available in signal mode"""
        raise NotImplementedError("MT5 data fetching not available in signal mode")
    
    def calculate_atr(self, data: pd.DataFrame, period: int = 14) -> pd.Series:
        """Calculate Average True Range"""
        
        high = data['high']
        low = data['low']
        close = data['close'].shift(1)
        
        # True Range calculation
        tr1 = high - low
        tr2 = abs(high - close)
        tr3 = abs(low - close)
        
        true_range = pd.concat([tr1, tr2, tr3], axis=1).max(axis=1)
        
        # ATR is the moving average of True Range
        atr = true_range.rolling(window=period).mean()
        
        return atr if isinstance(atr, pd.Series) else pd.Series(atr)
    
    def calculate_adx(self, data: pd.DataFrame, period: int = 14) -> pd.Series:
        """Calculate Average Directional Index (ADX)"""
        
        high = data['high']
        low = data['low']
        close = data['close']
        
        # Calculate directional movements
        dm_plus = high.diff()
        dm_minus = low.diff().abs()
        
        # Conditions for positive and negative directional movements
        dm_plus = dm_plus.where((dm_plus > dm_minus) & (dm_plus > 0), 0)
        dm_minus = dm_minus.where((dm_minus > dm_plus) & (dm_minus > 0), 0)
        
        # True Range
        atr_values = self.calculate_atr(data, period)
        
        # Smooth the directional movements
        dm_plus_smooth = dm_plus.rolling(window=period).sum()
        dm_minus_smooth = dm_minus.rolling(window=period).sum()
        atr_smooth = atr_values.rolling(window=period).sum()
        
        # Directional Indicators (DI)
        di_plus = 100 * (dm_plus_smooth / atr_smooth)
        di_minus = 100 * (dm_minus_smooth / atr_smooth)
        
        # Directional Index (DX)
        dx = 100 * abs(di_plus - di_minus) / (di_plus + di_minus)
        
        # ADX is the moving average of DX
        if isinstance(dx, pd.Series):
            adx = dx.rolling(window=period).mean()
        else:
            adx = pd.Series(dx).rolling(window=period).mean()
        
        # Ensure we return a Series
        return adx if isinstance(adx, pd.Series) else pd.Series(adx, name='adx')
    
    def get_current_price(self) -> float:
        """Get current market price"""
        try:
            # Use yfinance for signal mode
            ticker = yf.Ticker(self.yf_symbol)
            data = ticker.history(period="1d", interval="1m")
            if not data.empty:
                return float(data['Close'].iloc[-1])
                    
            raise ValueError("Could not get current price")
            
        except Exception as e:
            logger.error(f"Error getting current price: {e}")
            raise
    
    def validate_market_hours(self) -> bool:
        """Check if market is open for trading"""
        now = datetime.now()
        
        # Forex market is closed on weekends
        if now.weekday() >= 5:  # Saturday = 5, Sunday = 6
            return False
            
        # Additional market hour checks can be added here
        return True

# Global data fetcher instance
data_fetcher = DataFetcher()

def get_ohlc_data(timeframe: str, periods: Optional[int] = None) -> pd.DataFrame:
    """Convenience function to get OHLC data"""
    return data_fetcher.get_ohlc_data(timeframe, periods)

def calculate_atr(data: pd.DataFrame, period: int = 14) -> pd.Series:
    """Convenience function to calculate ATR"""
    return data_fetcher.calculate_atr(data, period)

def calculate_adx(data: pd.DataFrame, period: int = 14) -> pd.Series:
    """Convenience function to calculate ADX"""
    return data_fetcher.calculate_adx(data, period)

def get_current_price() -> float:
    """Convenience function to get current price"""
    return data_fetcher.get_current_price()

def validate_market_hours() -> bool:
    """Convenience function to check market hours"""
    return data_fetcher.validate_market_hours()