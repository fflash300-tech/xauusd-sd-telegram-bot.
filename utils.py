"""
Utility Functions
Common helper functions, constants, and utilities for the trading bot
"""

import logging
import json
import os
import shutil
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional, Union, Tuple
import hashlib
import time

# Optional imports
try:
    import psutil
    PSUTIL_AVAILABLE = True
except ImportError:
    psutil = None
    PSUTIL_AVAILABLE = False

# Constants
GOLD_SYMBOLS = {
    'yfinance': 'GC=F',
    'mt5': 'XAUUSD',
    'alternative': 'GOLD'
}

TIMEFRAME_MINUTES = {
    '1m': 1,
    '5m': 5,
    '15m': 15,
    '30m': 30,
    '1h': 60,
    '4h': 240,
    '1d': 1440
}

EMOJI_MAP = {
    'success': '✅',
    'error': '❌', 
    'warning': '⚠️',
    'info': 'ℹ️',
    'buy': '🟢',
    'sell': '🔴',
    'zone_supply': '🔴',
    'zone_demand': '🟢',
    'major': '⭐',
    'minor': '📍',
    'fresh': '🆕',
    'tested': '🔄',
    'high_confidence': '🔥',
    'medium_confidence': '⚡',
    'low_confidence': '💡',
    'money': '💰',
    'chart': '📊',
    'signal': '⚡',
    'rocket': '🚀',
    'clock': '⏰',
    'target': '🎯'
}

# Setup logging
def setup_logging(log_level: str = "INFO", log_file: Optional[str] = None) -> None:
    """Setup logging configuration"""
    
    level_map = {
        'DEBUG': logging.DEBUG,
        'INFO': logging.INFO,
        'WARNING': logging.WARNING,
        'ERROR': logging.ERROR,
        'CRITICAL': logging.CRITICAL
    }
    
    level = level_map.get(log_level.upper(), logging.INFO)
    
    # Create formatter
    formatter = logging.Formatter(
        '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    # Setup console handler
    console_handler = logging.StreamHandler()
    console_handler.setLevel(level)
    console_handler.setFormatter(formatter)
    
    # Setup file handler if specified
    handlers = [console_handler]
    if log_file:
        file_handler = logging.FileHandler(log_file)
        file_handler.setLevel(level)
        file_handler.setFormatter(formatter)
        handlers = handlers + [file_handler]
    
    # Configure root logger
    logging.basicConfig(
        level=level,
        handlers=handlers,
        force=True
    )

# Price and calculation utilities
def format_price(price: float, decimals: int = 2) -> str:
    """Format price with appropriate decimal places"""
    return f"${price:.{decimals}f}"

def format_percentage(value: float, decimals: int = 1) -> str:
    """Format percentage value"""
    return f"{value:.{decimals}f}%"

def format_currency(amount: float, decimals: int = 2) -> str:
    """Format currency amount"""
    return f"${amount:,.{decimals}f}"

def calculate_percentage_change(old_value: float, new_value: float) -> float:
    """Calculate percentage change between two values"""
    if old_value == 0:
        return 0.0
    return ((new_value - old_value) / old_value) * 100

def calculate_risk_reward_ratio(entry: float, stop_loss: float, take_profit: float) -> float:
    """Calculate risk-reward ratio"""
    risk = abs(entry - stop_loss)
    reward = abs(take_profit - entry)
    
    if risk == 0:
        return 0.0
    
    return reward / risk

def pip_value_calculator(symbol: str, lot_size: float, pip_size: float = 0.01) -> float:
    """Calculate pip value for position sizing"""
    # Simplified calculation for XAUUSD
    if symbol.upper() in ['XAUUSD', 'GOLD']:
        return lot_size * pip_size
    return lot_size * pip_size

# Time utilities
def is_market_open() -> bool:
    """Check if forex market is currently open"""
    now = datetime.now()
    
    # Forex market is closed on weekends
    if now.weekday() >= 5:  # Saturday = 5, Sunday = 6
        return False
    
    # Friday closes early (simplified check)
    if now.weekday() == 4 and now.hour >= 17:  # Friday 5 PM
        return False
    
    # Sunday opens late
    if now.weekday() == 6 and now.hour < 17:  # Sunday before 5 PM
        return False
    
    return True

def get_next_market_open() -> datetime:
    """Get next market open time"""
    now = datetime.now()
    
    if now.weekday() < 5:  # Monday to Friday
        if now.hour < 17:  # Before 5 PM
            return now.replace(hour=17, minute=0, second=0, microsecond=0)
        else:  # After 5 PM, next day
            next_day = now + timedelta(days=1)
            return next_day.replace(hour=17, minute=0, second=0, microsecond=0)
    else:  # Weekend
        days_until_sunday = (6 - now.weekday()) % 7
        if days_until_sunday == 0 and now.hour >= 17:  # Sunday after 5 PM
            return now.replace(hour=17, minute=0, second=0, microsecond=0)
        else:
            sunday = now + timedelta(days=days_until_sunday)
            return sunday.replace(hour=17, minute=0, second=0, microsecond=0)

def format_duration(seconds: float) -> str:
    """Format duration in human-readable format"""
    if seconds < 60:
        return f"{seconds:.0f}s"
    elif seconds < 3600:
        return f"{seconds/60:.1f}m"
    elif seconds < 86400:
        return f"{seconds/3600:.1f}h"
    else:
        return f"{seconds/86400:.1f}d"

# Data validation utilities
def validate_price(price: float) -> bool:
    """Validate if price is reasonable for XAUUSD"""
    # Gold price typically ranges from $1000 to $3000
    return 1000.0 <= price <= 5000.0

def validate_lot_size(lot_size: float) -> bool:
    """Validate lot size"""
    return 0.01 <= lot_size <= 100.0

def validate_percentage(percentage: float, min_val: float = 0.0, max_val: float = 100.0) -> bool:
    """Validate percentage value"""
    return min_val <= percentage <= max_val

# String utilities
def truncate_string(text: str, max_length: int = 50) -> str:
    """Truncate string to maximum length"""
    if len(text) <= max_length:
        return text
    return text[:max_length-3] + "..."

def format_zone_id(zone_type: str, timestamp: datetime, price: float) -> str:
    """Format a consistent zone ID"""
    timestamp_str = timestamp.strftime("%Y%m%d_%H%M%S")
    price_str = f"{int(price * 100)}"  # Convert to cents
    return f"{zone_type}_{timestamp_str}_{price_str}"

def format_trade_id(signal_id: str, trade_number: int) -> str:
    """Format a consistent trade ID"""
    return f"{signal_id}_trade_{trade_number}"

# File and data utilities
def safe_json_load(file_path: str) -> Dict:
    """Safely load JSON file"""
    try:
        if os.path.exists(file_path):
            with open(file_path, 'r') as f:
                return json.load(f)
        return {}
    except Exception as e:
        logging.error(f"Error loading JSON file {file_path}: {e}")
        return {}

def safe_json_save(data: Dict, file_path: str) -> bool:
    """Safely save data to JSON file"""
    try:
        os.makedirs(os.path.dirname(file_path), exist_ok=True)
        with open(file_path, 'w') as f:
            json.dump(data, f, indent=2, default=str)
        return True
    except Exception as e:
        logging.error(f"Error saving JSON file {file_path}: {e}")
        return False

def create_backup(source_file: str, backup_dir: str = "backups") -> bool:
    """Create backup of a file"""
    try:
        if not os.path.exists(source_file):
            return False
        
        os.makedirs(backup_dir, exist_ok=True)
        
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = os.path.basename(source_file)
        backup_file = os.path.join(backup_dir, f"{timestamp}_{filename}")
        
        shutil.copy2(source_file, backup_file)
        
        return True
    except Exception as e:
        logging.error(f"Error creating backup: {e}")
        return False

# Hash and security utilities
def generate_hash(data: str) -> str:
    """Generate MD5 hash of data"""
    return hashlib.md5(data.encode()).hexdigest()

def generate_signal_id(zone_id: str, timestamp: datetime) -> str:
    """Generate unique signal ID"""
    data = f"{zone_id}_{timestamp.isoformat()}"
    hash_part = generate_hash(data)[:8]
    return f"signal_{hash_part}_{timestamp.strftime('%Y%m%d_%H%M%S')}"

# Performance utilities
def timer_decorator(func):
    """Decorator to time function execution"""
    def wrapper(*args, **kwargs):
        start_time = time.time()
        result = func(*args, **kwargs)
        end_time = time.time()
        logging.debug(f"{func.__name__} executed in {end_time - start_time:.4f} seconds")
        return result
    return wrapper

def rate_limiter(calls_per_second: int = 1):
    """Rate limiting decorator"""
    min_interval = 1.0 / calls_per_second
    last_called = [0.0]
    
    def decorator(func):
        def wrapper(*args, **kwargs):
            elapsed = time.time() - last_called[0]
            left_to_wait = min_interval - elapsed
            if left_to_wait > 0:
                time.sleep(left_to_wait)
            result = func(*args, **kwargs)
            last_called[0] = time.time()
            return result
        return wrapper
    return decorator

# Message formatting utilities
def format_telegram_message(title: str, content: Dict, emoji_prefix: Optional[str] = None) -> str:
    """Format a structured Telegram message"""
    
    if emoji_prefix and emoji_prefix in EMOJI_MAP:
        title = f"{EMOJI_MAP[emoji_prefix]} {title}"
    
    message = f"**{title}**\n\n"
    
    for key, value in content.items():
        # Format key
        formatted_key = key.replace('_', ' ').title()
        
        # Format value based on type
        if isinstance(value, float):
            if 'price' in key.lower() or 'profit' in key.lower() or 'loss' in key.lower():
                formatted_value = format_currency(value)
            elif 'rate' in key.lower() or 'percentage' in key.lower():
                formatted_value = format_percentage(value)
            else:
                formatted_value = f"{value:.3f}"
        elif isinstance(value, bool):
            formatted_value = "✅" if value else "❌"
        elif isinstance(value, list):
            formatted_value = ", ".join(str(v) for v in value)
        else:
            formatted_value = str(value)
        
        message += f"• {formatted_key}: {formatted_value}\n"
    
    return message

def format_zone_message(zone, current_price: float) -> str:
    """Format zone information for Telegram"""
    
    zone_emoji = EMOJI_MAP['zone_supply'] if zone.zone_type == 'supply' else EMOJI_MAP['zone_demand']
    strength_emoji = EMOJI_MAP['major'] if zone.strength == 'major' else EMOJI_MAP['minor']
    fresh_emoji = EMOJI_MAP['fresh'] if zone.is_fresh else EMOJI_MAP['tested']
    
    distance = min(abs(current_price - zone.low), abs(current_price - zone.high))
    
    content = {
        'Type': f"{zone_emoji} {zone.zone_type.upper()}",
        'Strength': f"{strength_emoji} {zone.strength}",
        'Status': f"{fresh_emoji} {'Fresh' if zone.is_fresh else 'Tested'}",
        'Range': f"${zone.low:.2f} - ${zone.high:.2f}",
        'Distance': f"${distance:.2f}",
        'Tests': zone.tested_count,
        'ID': zone.id
    }
    
    return format_telegram_message("Zone Information", content)

def format_signal_message(signal, position_summary: Dict) -> str:
    """Format signal information for Telegram"""
    
    signal_emoji = EMOJI_MAP['buy'] if signal.signal_type == 'buy' else EMOJI_MAP['sell']
    confidence_emoji = EMOJI_MAP[f'{signal.confidence}_confidence']
    
    content = {
        'Direction': f"{signal_emoji} {signal.signal_type.upper()}",
        'Confidence': f"{confidence_emoji} {signal.confidence.upper()}",
        'Zone Type': signal.zone.zone_type,
        'Zone Strength': signal.zone.strength,
        'Entry Price': signal.entry_price,
        'Stop Loss': signal.stop_loss,
        'Take Profit 1': signal.take_profits[0],
        'Take Profit 2': signal.take_profits[1],
        'Take Profit 3': signal.take_profits[2],
        'Position Size': f"{position_summary['position_size']['lots']:.2f} lots",
        'Risk Amount': position_summary['risk_metrics']['risk_amount'],
        'Risk Percentage': position_summary['risk_metrics']['risk_percentage'],
        'Confirmation': signal.confirmation_type
    }
    
    return format_telegram_message("Trading Signal", content, 'signal')

# Error handling utilities
def safe_execute(func, *args, default=None, log_errors=True, **kwargs):
    """Safely execute a function with error handling"""
    try:
        return func(*args, **kwargs)
    except Exception as e:
        if log_errors:
            logging.error(f"Error executing {func.__name__}: {e}")
        return default

def retry_on_failure(max_retries: int = 3, delay: float = 1.0):
    """Decorator to retry function on failure"""
    def decorator(func):
        def wrapper(*args, **kwargs):
            last_exception = None
            
            for attempt in range(max_retries):
                try:
                    return func(*args, **kwargs)
                except Exception as e:
                    last_exception = e
                    if attempt < max_retries - 1:
                        time.sleep(delay * (attempt + 1))  # Exponential backoff
                        continue
                    else:
                        raise last_exception
            
        return wrapper
    return decorator

# Configuration utilities
def load_env_vars() -> Dict[str, Any]:
    """Load environment variables for configuration"""
    
    env_vars = {
        'TELEGRAM_BOT_TOKEN': os.getenv('TELEGRAM_BOT_TOKEN', ''),
        'AUTHORIZED_USERS': os.getenv('AUTHORIZED_USERS', ''),
        'BOT_MODE': os.getenv('BOT_MODE', 'signal'),
        'DRY_RUN': os.getenv('DRY_RUN', 'false').lower() == 'true',
        'MT5_LOGIN': int(os.getenv('MT5_LOGIN', '0')),
        'MT5_PASSWORD': os.getenv('MT5_PASSWORD', ''),
        'MT5_SERVER': os.getenv('MT5_SERVER', ''),
        'MT5_PATH': os.getenv('MT5_PATH', ''),
        'DATABASE_PATH': os.getenv('DATABASE_PATH', 'trading_data.db'),
        'LOG_LEVEL': os.getenv('LOG_LEVEL', 'INFO'),
        'LOG_FILE': os.getenv('LOG_FILE', '')
    }
    
    return env_vars

def validate_environment() -> Tuple[bool, List[str]]:
    """Validate environment configuration"""
    
    errors = []
    
    # Check required environment variables
    required_vars = ['TELEGRAM_BOT_TOKEN']
    
    for var in required_vars:
        if not os.getenv(var):
            errors.append(f"Missing required environment variable: {var}")
    
    # Validate bot token format
    bot_token = os.getenv('TELEGRAM_BOT_TOKEN', '')
    if bot_token and ':' not in bot_token:
        errors.append("Invalid TELEGRAM_BOT_TOKEN format")
    
    # Validate authorized users
    authorized_users = os.getenv('AUTHORIZED_USERS', '')
    if authorized_users:
        try:
            [int(user_id.strip()) for user_id in authorized_users.split(',')]
        except ValueError:
            errors.append("Invalid AUTHORIZED_USERS format (should be comma-separated integers)")
    
    return len(errors) == 0, errors

# Health check utilities
def system_health_check() -> Dict[str, Any]:
    """Perform system health check"""
    
    health_status = {
        'timestamp': datetime.now().isoformat(),
        'status': 'healthy',
        'checks': {}
    }
    
    # Check disk space
    try:
        total, used, free = shutil.disk_usage(".")
        health_status['checks']['disk_space'] = {
            'free_gb': free // (1024**3),
            'used_percentage': (used / total) * 100,
            'status': 'ok' if free > 1024**3 else 'warning'  # Warning if less than 1GB free
        }
    except Exception as e:
        health_status['checks']['disk_space'] = {'status': 'error', 'error': str(e)}
    
    # Check memory usage
    if PSUTIL_AVAILABLE and psutil is not None:
        try:
            memory = psutil.virtual_memory()
            health_status['checks']['memory'] = {
                'used_percentage': memory.percent,
                'available_gb': memory.available // (1024**3),
                'status': 'ok' if memory.percent < 80 else 'warning'
            }
        except Exception as e:
            health_status['checks']['memory'] = {'status': 'error', 'error': str(e)}
    else:
        health_status['checks']['memory'] = {'status': 'unavailable', 'reason': 'psutil not installed'}
    
    # Check if any checks failed
    failed_checks = [k for k, v in health_status['checks'].items() if v.get('status') in ['error', 'warning']]
    if failed_checks:
        health_status['status'] = 'degraded' if any(
            health_status['checks'][k].get('status') == 'warning' for k in failed_checks
        ) else 'unhealthy'
    
    return health_status