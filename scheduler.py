"""
Trading Scheduler Module
Handles automated zone scanning, signal detection, and trade execution
"""

import asyncio
import logging
from datetime import datetime, timedelta
from typing import Dict, List
import threading
import time

from config import config
from data import get_current_price, validate_market_hours
from zones import detect_zones, get_all_zones
from signals import scan_for_signals, validate_signal
from risk import calculate_position_size, validate_new_trade, generate_position_summary
from storage import save_signal, save_trade, get_open_trades, update_trade_status

logger = logging.getLogger(__name__)

class TradingScheduler:
    """Main trading scheduler"""
    
    def __init__(self, bot_instance=None):
        self.bot = bot_instance
        self.config = config.trading
        self.is_running = False
        self.scheduler_thread = None
        
        # Tracking variables
        self.last_zone_scan = None
        self.last_signal_scan = None
        self.last_position_check = None
        
        # Start the scheduler
        self.start()
    
    def start(self):
        """Start the trading scheduler"""
        
        if self.is_running:
            logger.warning("Scheduler is already running")
            return
        
        self.is_running = True
        self.scheduler_thread = threading.Thread(target=self._run_scheduler, daemon=True)
        self.scheduler_thread.start()
        
        logger.info("Trading scheduler started")
    
    def stop(self):
        """Stop the trading scheduler"""
        
        self.is_running = False
        if self.scheduler_thread:
            self.scheduler_thread.join(timeout=5)
        
        logger.info("Trading scheduler stopped")
    
    def _run_scheduler(self):
        """Main scheduler loop"""
        
        while self.is_running:
            try:
                # Check if market is open
                if not validate_market_hours():
                    logger.debug("Market is closed, skipping scans")
                    time.sleep(60)  # Check every minute
                    continue
                
                current_time = datetime.now()
                
                # Zone scanning (every 5 minutes)
                if self._should_scan_zones(current_time):
                    self._scan_zones()
                    self.last_zone_scan = current_time
                
                # Signal scanning (every minute)
                if self._should_scan_signals(current_time):
                    asyncio.run(self._scan_signals())
                    self.last_signal_scan = current_time
                
                # Position monitoring (every 30 seconds)
                if self._should_check_positions(current_time):
                    self._check_positions()
                    self.last_position_check = current_time
                
                # Sleep for the scan interval
                time.sleep(self.config.SCAN_INTERVAL_SECONDS)
                
            except Exception as e:
                logger.error(f"Error in scheduler loop: {e}")
                time.sleep(10)  # Wait before retrying
    
    def _should_scan_zones(self, current_time: datetime) -> bool:
        """Check if zones should be scanned"""
        
        if self.last_zone_scan is None:
            return True
        
        time_since_last = (current_time - self.last_zone_scan).total_seconds()
        return time_since_last >= self.config.ZONE_RECOMPUTE_INTERVAL_SECONDS
    
    def _should_scan_signals(self, current_time: datetime) -> bool:
        """Check if signals should be scanned"""
        
        if self.last_signal_scan is None:
            return True
        
        time_since_last = (current_time - self.last_signal_scan).total_seconds()
        return time_since_last >= self.config.SCAN_INTERVAL_SECONDS
    
    def _should_check_positions(self, current_time: datetime) -> bool:
        """Check if positions should be monitored"""
        
        if self.last_position_check is None:
            return True
        
        time_since_last = (current_time - self.last_position_check).total_seconds()
        return time_since_last >= 30  # Check every 30 seconds
    
    def _scan_zones(self):
        """Scan for new zones"""
        
        try:
            logger.debug("Scanning for zones...")
            zones = detect_zones()
            
            if zones:
                logger.info(f"Detected {len(zones)} zones")
                
                # Send announcement if bot is available
                if self.bot and self.bot.live_announcements:
                    major_zones = sum(1 for z in zones if z.strength == "major")
                    message = f"📊 Zone Update: {len(zones)} zones detected ({major_zones} major)"
                    asyncio.run(self.bot.announcement_handler(message, "info"))
            
        except Exception as e:
            logger.error(f"Error scanning zones: {e}")
    
    async def _scan_signals(self):
        """Scan for trading signals"""
        
        try:
            logger.debug("Scanning for signals...")
            signals = scan_for_signals()
            
            for signal in signals:
                if not validate_signal(signal):
                    continue
                
                # Get account balance (signal mode uses default balance)
                balance = 10000.0
                
                # Validate trade
                open_trades = get_open_trades()
                is_valid, reason = validate_new_trade(signal, balance, open_trades)
                
                if not is_valid:
                    logger.debug(f"Signal validation failed: {reason}")
                    continue
                
                # Save signal to database
                save_signal(signal)
                
                # Send signal announcement
                await self._announce_signal(signal, balance)
                
        except Exception as e:
            logger.error(f"Error scanning signals: {e}")
    

    async def _announce_signal(self, signal, balance: float):
        """Announce signal in signal-only mode"""
        
        try:
            if not self.bot or not self.bot.live_announcements:
                return
            
            position_summary = generate_position_summary(signal, balance)
            
            signal_emoji = "🟢" if signal.signal_type == "buy" else "🔴"
            confidence_emoji = {"high": "🔥", "medium": "⚡", "low": "💡"}[signal.confidence]
            
            message = f"{signal_emoji} {confidence_emoji} **{signal.signal_type.upper()} SIGNAL**\n\n"
            message += f"**Zone:** {signal.zone.zone_type} ({signal.zone.strength})\n"
            message += f"**Entry:** ${signal.entry_price:.2f}\n"
            message += f"**Stop Loss:** ${signal.stop_loss:.2f}\n"
            message += f"**Take Profits:**\n"
            message += f"• TP1: ${signal.take_profits[0]:.2f} (R:R {signal.risk_reward_ratios[0]:.1f})\n"
            message += f"• TP2: ${signal.take_profits[1]:.2f} (R:R {signal.risk_reward_ratios[1]:.1f})\n"
            message += f"• TP3: ${signal.take_profits[2]:.2f} (R:R {signal.risk_reward_ratios[2]:.1f})\n\n"
            message += f"**Position:** {position_summary['position_size']['lots']:.2f} lots\n"
            message += f"**Risk:** ${position_summary['risk_metrics']['risk_amount']:.2f}\n"
            message += f"**Confirmation:** {signal.confirmation_type}\n\n"
            message += f"Use /signals to see all active signals"
            
            await self.bot.announcement_handler(message, "signal")
            
        except Exception as e:
            logger.error(f"Error announcing signal: {e}")
    
    def _check_positions(self):
        """Monitor tracked positions in signal mode"""
        
        try:
            # In signal mode, just check database positions
            positions = get_open_trades()
            
            if positions:
                logger.debug(f"Monitoring {len(positions)} tracked positions")
            
        except Exception as e:
            logger.error(f"Error checking positions: {e}")
    

class BackgroundMonitor:
    """Background monitoring for various system health checks"""
    
    def __init__(self):
        self.is_running = False
        self.monitor_thread = None
    
    def start(self):
        """Start background monitoring"""
        
        if self.is_running:
            return
        
        self.is_running = True
        self.monitor_thread = threading.Thread(target=self._run_monitor, daemon=True)
        self.monitor_thread.start()
        
        logger.info("Background monitor started")
    
    def stop(self):
        """Stop background monitoring"""
        
        self.is_running = False
        if self.monitor_thread:
            self.monitor_thread.join(timeout=5)
        
        logger.info("Background monitor stopped")
    
    def _run_monitor(self):
        """Main monitoring loop"""
        
        while self.is_running:
            try:
                # Check database health
                self._check_database_health()
                
                # Check data connection
                self._check_data_connection()
                
                # Clean up old data periodically
                if datetime.now().hour == 2:  # 2 AM cleanup
                    self._cleanup_old_data()
                
                # Sleep for 5 minutes
                time.sleep(300)
                
            except Exception as e:
                logger.error(f"Error in background monitor: {e}")
                time.sleep(60)
    
    def _check_database_health(self):
        """Check database connectivity and performance"""
        
        try:
            # Simple database health check
            from storage import db
            test_result = db.get_bot_setting("health_check", "ok")
            db.save_bot_setting("last_health_check", datetime.now().isoformat())
            
        except Exception as e:
            logger.error(f"Database health check failed: {e}")
    
    def _check_data_connection(self):
        """Check data source connectivity"""
        
        try:
            current_price = get_current_price()
            if current_price > 0:
                logger.debug(f"Data connection OK - Current price: ${current_price:.2f}")
            else:
                logger.warning("Data connection issue - invalid price received")
                
        except Exception as e:
            logger.error(f"Data connection check failed: {e}")
    
    def _check_mt5_connection(self):
        """Check MT5 connection health - Signal mode only"""
        
        try:
            # MT5 trading removed for cloud deployment
            # Use demo balance for signal mode
            balance = 10000.0
            logger.debug(f"Signal mode - Demo balance: ${balance:.2f}")
                
        except Exception as e:
            logger.error(f"Connection check failed: {e}")
    
    def _cleanup_old_data(self):
        """Clean up old database records"""
        
        try:
            from storage import db
            db.cleanup_old_data(days_to_keep=90)
            logger.info("Database cleanup completed")
            
        except Exception as e:
            logger.error(f"Database cleanup failed: {e}")

# Global instances
scheduler = None
monitor = BackgroundMonitor()

def start_scheduler(bot_instance=None):
    """Start the trading scheduler"""
    global scheduler
    if scheduler is None:
        scheduler = TradingScheduler(bot_instance)
    monitor.start()

def stop_scheduler():
    """Stop the trading scheduler"""
    global scheduler
    if scheduler:
        scheduler.stop()
        scheduler = None
    monitor.stop()