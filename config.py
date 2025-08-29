"""
XAUUSD Trading Bot Configuration
Production-ready forex trading system with Telegram interface
"""

import os
from dataclasses import dataclass
from typing import Dict, Any
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

@dataclass
class TradingConfig:
    """Core trading configuration"""
    
    # Instrument settings
    SYMBOL: str = "XAUUSD"
    TIMEFRAME_ZONE: str = "15m"  # Zone detection timeframe
    TIMEFRAME_ENTRY: str = "5m"  # Entry confirmation timeframe
    
    # Zone detection parameters
    LOOKBACK_CANDLES: int = 300  # Scan last 300 candles on 15m
    BODY_TO_RANGE_RATIO: float = 0.4  # Max body size for base candles
    ZONE_DEPARTURE_ATR_MULTIPLIER: float = 1.5  # Price must leave zone by this much
    ZONE_DEPARTURE_MAX_CANDLES: int = 6  # Within this many candles
    MIN_IMPULSIVE_CANDLES: int = 2  # For major zone classification
    
    # Entry confirmation parameters
    CONFIRMATION_ATR_MULTIPLIER: float = 1.0  # Strong momentum candle threshold
    REJECTION_WICK_RATIO: float = 0.5  # Minimum wick size in zone direction
    ADX_THRESHOLD: float = 18.0  # Optional ADX filter
    USE_ADX_FILTER: bool = True
    
    # Risk management
    RISK_PER_TRADE: float = 1.0  # Percentage of balance per trade
    STOP_LOSS_BUFFER_MULTIPLIER: float = 0.5  # SL buffer as ATR multiplier
    
    # Trade targets (Risk:Reward ratios)
    TP1_RR: float = 2.0  # First trade target
    TP2_RR: float = 3.0  # Second trade target
    # TP3 = nearest opposite zone
    
    # Safety limits
    MAX_DAILY_LOSS: float = 5.0  # Max daily loss percentage
    MAX_CONCURRENT_TRADES: int = 9  # Max trades (3 per zone, max 3 zones)
    
    # Scanning intervals
    SCAN_INTERVAL_SECONDS: int = 60  # General scanning every minute
    ZONE_RECOMPUTE_INTERVAL_SECONDS: int = 300  # Recompute zones every 5 minutes
    
    # ATR periods
    ATR_PERIOD: int = 14
    ADX_PERIOD: int = 14

@dataclass
class BotConfig:
    """Telegram bot configuration"""
    
    # Bot token from BotFather
    TELEGRAM_BOT_TOKEN: str = os.getenv("TELEGRAM_BOT_TOKEN", "")
    
    # Authorized users (comma-separated chat IDs)
    AUTHORIZED_USERS: str = os.getenv("AUTHORIZED_USERS", "")
    
    # Operational mode
    MODE: str = os.getenv("BOT_MODE", "signal")  # "signal" or "mt5"
    
    # Live announcements
    LIVE_ANNOUNCEMENTS: bool = True
    
    # Dry run mode for testing
    DRY_RUN: bool = os.getenv("DRY_RUN", "false").lower() == "true"
    
    # Port for cloud deployment
    PORT: int = int(os.getenv("PORT", "8080"))

@dataclass
class MT5Config:
    """MetaTrader 5 configuration"""
    
    # MT5 connection settings
    MT5_LOGIN: int = int(os.getenv("MT5_LOGIN", "0"))
    MT5_PASSWORD: str = os.getenv("MT5_PASSWORD", "")
    MT5_SERVER: str = os.getenv("MT5_SERVER", "")
    MT5_PATH: str = os.getenv("MT5_PATH", "")
    
    # Trading parameters
    MAGIC_NUMBER: int = 123456789
    SLIPPAGE: int = 10  # Points
    
    # Position sizing
    LOT_SIZE: float = 0.01  # Default lot size
    MAX_LOT_SIZE: float = 1.0  # Maximum lot size

@dataclass
class DataConfig:
    """Data source configuration"""
    
    # Data source settings
    DATA_SOURCE: str = "yfinance"  # "yfinance" or "mt5"
    
    # yfinance settings
    YF_SYMBOL: str = "GC=F"  # Gold futures symbol for yfinance
    
    # Data storage
    DATABASE_PATH: str = "trading_data.db"
    BACKUP_INTERVAL_HOURS: int = 24

class Config:
    """Main configuration class"""
    
    def __init__(self):
        self.trading = TradingConfig()
        self.bot = BotConfig()
        self.mt5 = MT5Config()
        self.data = DataConfig()
        
        # Validate configuration
        self._validate_config()
    
    def _validate_config(self):
        """Validate configuration settings"""
        if not self.bot.TELEGRAM_BOT_TOKEN:
            raise ValueError("TELEGRAM_BOT_TOKEN is required")
        
        if self.bot.MODE not in ["signal", "mt5"]:
            raise ValueError("BOT_MODE must be 'signal' or 'mt5'")
        
        if self.bot.MODE == "mt5":
            if not all([self.mt5.MT5_LOGIN, self.mt5.MT5_PASSWORD, self.mt5.MT5_SERVER]):
                raise ValueError("MT5 credentials are required for MT5 mode")
    
    def get_authorized_users(self) -> list:
        """Get list of authorized user IDs"""
        if not self.bot.AUTHORIZED_USERS:
            return []
        return [int(user_id.strip()) for user_id in self.bot.AUTHORIZED_USERS.split(",")]
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert config to dictionary for display"""
        return {
            "Trading": {
                "Symbol": self.trading.SYMBOL,
                "Zone Timeframe": self.trading.TIMEFRAME_ZONE,
                "Entry Timeframe": self.trading.TIMEFRAME_ENTRY,
                "Risk per Trade": f"{self.trading.RISK_PER_TRADE}%",
                "Max Daily Loss": f"{self.trading.MAX_DAILY_LOSS}%",
                "Use ADX Filter": self.trading.USE_ADX_FILTER,
            },
            "Bot": {
                "Mode": self.bot.MODE,
                "Live Announcements": self.bot.LIVE_ANNOUNCEMENTS,
                "Dry Run": self.bot.DRY_RUN,
            },
            "Data": {
                "Source": self.data.DATA_SOURCE,
                "Database": self.data.DATABASE_PATH,
            }
        }

# Global config instance
config = Config()