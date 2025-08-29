"""
Main Telegram Bot Application
Complete trading bot interface with all commands and functionality
"""

import logging
import asyncio
from datetime import datetime
from typing import List, Dict
import json

from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, MessageHandler, CallbackQueryHandler, ContextTypes, filters
from telegram.constants import ParseMode

from config import config
from data import get_current_price, validate_market_hours
from zones import detect_zones, get_all_zones, get_zone_by_id, mark_zone_tested
from signals import scan_for_signals, validate_signal
from risk import calculate_position_size, validate_new_trade, generate_position_summary
from storage import (save_signal, save_trade, get_open_trades, get_trading_statistics, 
                    update_trade_status, db)
from scheduler import TradingScheduler

# Configure logging
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

class TradingBot:
    """Main trading bot class"""
    
    def __init__(self):
        self.config = config
        self.scheduler = None
        self.application = None
        self.authorized_users = config.get_authorized_users()
        
        # Bot state
        self.live_announcements = config.bot.LIVE_ANNOUNCEMENTS
        self.current_mode = config.bot.MODE
        self.is_running = False
        
        # Trading state
        self.last_zone_scan = None
        self.last_signal_scan = None
        
    def is_authorized(self, user_id: int) -> bool:
        """Check if user is authorized"""
        return not self.authorized_users or user_id in self.authorized_users
    
    async def start_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /start command"""
        
        if not update.effective_user:
            return
            
        user_id = update.effective_user.id
        if not self.is_authorized(user_id):
            if update.message:
                await update.message.reply_text("❌ You are not authorized to use this bot.")
            return
        
        welcome_text = f"""
🚀 **XAUUSD Trading Bot** 🚀

Welcome to your professional forex trading assistant!

**Current Status:**
• Mode: {self.current_mode.upper()}
• Live Announcements: {'✅' if self.live_announcements else '❌'}
• Market: {'🟢 Open' if validate_market_hours() else '🔴 Closed'}

**Available Commands:**
/zones - 📊 View active S&D zones
/signals - ⚡ Get latest trading signals  
/watch - 🔔 Toggle live announcements
/risk [%] - ⚖️ Set risk per trade
/stats - 📈 View trading statistics
/mode [signal|mt5] - 🔧 Switch operation mode
/positions - 💼 View open positions
/balance - 💰 Check account balance
/help - ❓ Show detailed help

**Strategy:** Pure Supply & Demand with confirmation
**Timeframes:** 15m zones, 5m entries
**Risk Management:** 1-3 staggered trades per zone

Ready to start trading! Use /help for detailed instructions.
        """
        
        keyboard = [
            [InlineKeyboardButton("📊 View Zones", callback_data="zones"),
             InlineKeyboardButton("⚡ Scan Signals", callback_data="scan_signals")],
            [InlineKeyboardButton("📈 Statistics", callback_data="stats"),
             InlineKeyboardButton("💼 Positions", callback_data="positions")]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        if update.message:
            await update.message.reply_text(welcome_text, parse_mode=ParseMode.MARKDOWN, reply_markup=reply_markup)
    
    async def help_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /help command"""
        
        if not update.effective_user:
            return
            
        user_id = update.effective_user.id
        if not self.is_authorized(user_id):
            return
        
        help_text = """
📖 **Detailed Command Guide**

**Zone Management:**
• `/zones` - View all active Supply & Demand zones
• `/reset_zone <ID>` - Reset zone to allow re-trading

**Signal & Trading:**
• `/signals` - Get current trading signals
• `/watch` - Toggle live signal announcements
• `/positions` - View open positions
• `/balance` - Check account balance

**Risk Management:**
• `/risk 0.5` - Set risk to 0.5% per trade
• `/risk` - View current risk settings

**Statistics & Analysis:**
• `/stats` - Trading performance statistics
• `/stats 7` - Statistics for last 7 days

**Configuration:**
• `/mode signal` - Signal-only mode (notifications)
• `/mode mt5` - Auto-trading with MT5
• `/config` - View current configuration

**Strategy Details:**

🎯 **Zone Detection (15m):**
• Rally-Base-Rally = Demand Zone
• Drop-Base-Drop = Supply Zone  
• Major zones: Fresh, strong departure (≥1.5 ATR)
• Minor zones: Weaker or retested zones

⚡ **Entry Confirmation (5m):**
• Bullish/Bearish engulfing patterns
• Strong momentum candles (≥1.0 ATR)
• Rejection wicks (≥50% of range)
• Optional: ADX filter (≥18)

💰 **Trade Management:**
• 3 staggered trades per valid signal
• TP1: 1:2 R:R | TP2: 1:3 R:R | TP3: Opposite zone
• SL: Beyond zone edge + 0.5 ATR buffer
• Auto-close on zone invalidation

⚖️ **Risk Rules:**
• Max 1% risk per trade (configurable)
• Max 5% daily loss limit
• Max 9 concurrent trades (3 zones × 3 trades)
• Each zone can only produce one trade set

For support or questions, check the documentation!
        """
        
        if update.message:
            await update.message.reply_text(help_text, parse_mode=ParseMode.MARKDOWN)
    
    async def zones_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /zones command"""
        
        if not update.effective_user:
            return
            
        user_id = update.effective_user.id
        if not self.is_authorized(user_id):
            return
        
        try:
            # Detect fresh zones
            zones = detect_zones()
            current_price = get_current_price()
            
            if not zones:
                if update.message:
                    await update.message.reply_text("📊 No active zones detected. Market may be consolidating.")
                return
            
            zones_text = f"📊 **Active Supply & Demand Zones** (Price: ${current_price:.2f})\n\n"
            
            # Sort zones by distance from current price
            zones_with_distance = []
            for zone in zones:
                distance = min(abs(current_price - zone.low), abs(current_price - zone.high))
                zones_with_distance.append((zone, distance))
            
            zones_with_distance.sort(key=lambda x: x[1])
            
            for i, (zone, distance) in enumerate(zones_with_distance[:10]):  # Show top 10
                zone_type_emoji = "🔴" if zone.zone_type == "supply" else "🟢"
                strength_emoji = "⭐" if zone.strength == "major" else "📍"
                fresh_emoji = "🆕" if zone.is_fresh else "🔄"
                
                zones_text += f"{zone_type_emoji} {strength_emoji} {fresh_emoji} **{zone.zone_type.upper()}** Zone\n"
                zones_text += f"• Range: ${zone.low:.2f} - ${zone.high:.2f}\n"
                zones_text += f"• Distance: ${distance:.2f}\n"
                zones_text += f"• Strength: {zone.strength} | Tests: {zone.tested_count}\n"
                zones_text += f"• ID: `{zone.id}`\n\n"
            
            if len(zones) > 10:
                zones_text += f"... and {len(zones) - 10} more zones\n"
            
            keyboard = [
                [InlineKeyboardButton("🔄 Refresh Zones", callback_data="refresh_zones"),
                 InlineKeyboardButton("⚡ Scan Signals", callback_data="scan_signals")]
            ]
            reply_markup = InlineKeyboardMarkup(keyboard)
            
            if update.effective_message:
                await update.effective_message.reply_text(zones_text, parse_mode=ParseMode.MARKDOWN, reply_markup=reply_markup)
            
        except Exception as e:
            logger.error(f"Error in zones command: {e}")
            if update.effective_message:
                await update.effective_message.reply_text(f"❌ Error getting zones: {e}")
    
    async def signals_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /signals command"""
        
        if not update.effective_user:
            return
            
        user_id = update.effective_user.id
        if not self.is_authorized(user_id):
            return
        
        try:
            if update.effective_message:
                await update.effective_message.reply_text("🔍 Scanning for trading signals...")
            
            # Scan for signals
            signals = scan_for_signals()
            
            if not signals:
                if update.effective_message:
                    await update.effective_message.reply_text("⚡ No trading signals found at current price levels.")
                return
            
            # Get account balance for position sizing
            balance = self._get_account_balance()
            
            signals_text = f"⚡ **Trading Signals Found: {len(signals)}**\n\n"
            
            for i, signal in enumerate(signals[:3]):  # Show top 3 signals
                # Validate signal
                if not validate_signal(signal):
                    continue
                
                # Calculate position details
                position_summary = generate_position_summary(signal, balance)
                
                signal_emoji = "🟢" if signal.signal_type == "buy" else "🔴"
                confidence_emoji = {"high": "🔥", "medium": "⚡", "low": "💡"}[signal.confidence]
                
                signals_text += f"{signal_emoji} {confidence_emoji} **{signal.signal_type.upper()}** Signal\n"
                signals_text += f"• Zone: {signal.zone.zone_type} ({signal.zone.strength})\n"
                signals_text += f"• Entry: ${signal.entry_price:.2f}\n"
                signals_text += f"• Stop Loss: ${signal.stop_loss:.2f}\n"
                signals_text += f"• Take Profits: ${signal.take_profits[0]:.2f} | ${signal.take_profits[1]:.2f} | ${signal.take_profits[2]:.2f}\n"
                signals_text += f"• Risk/Reward: {signal.risk_reward_ratios[0]:.1f} | {signal.risk_reward_ratios[1]:.1f} | {signal.risk_reward_ratios[2]:.1f}\n"
                signals_text += f"• Position: {position_summary['position_size']['lots']:.2f} lots\n"
                signals_text += f"• Risk: ${position_summary['risk_metrics']['risk_amount']:.2f} ({position_summary['risk_metrics']['risk_percentage']:.1f}%)\n"
                signals_text += f"• Confirmation: {signal.confirmation_type}\n\n"
            
            # Add action buttons for signal mode
            keyboard = [
                [InlineKeyboardButton("🔄 Refresh", callback_data="scan_signals"),
                 InlineKeyboardButton("📊 View Zones", callback_data="zones")]
            ]
            
            reply_markup = InlineKeyboardMarkup(keyboard)
            
            if update.effective_message:
                await update.effective_message.reply_text(signals_text, parse_mode=ParseMode.MARKDOWN, reply_markup=reply_markup)
            
        except Exception as e:
            logger.error(f"Error in signals command: {e}")
            if update.effective_message:
                await update.effective_message.reply_text(f"❌ Error scanning signals: {e}")
    
    async def stats_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /stats command"""
        
        if not update.effective_user:
            return
            
        user_id = update.effective_user.id
        if not self.is_authorized(user_id):
            return
        
        try:
            # Get period from arguments
            args = context.args
            days = int(args[0]) if args and args[0].isdigit() else 30
            
            stats = get_trading_statistics(days)
            
            if stats.get('total_trades', 0) == 0:
                if update.effective_message:
                    await update.effective_message.reply_text(f"📈 No trading data available for the last {days} days.")
                return
            
            # Format statistics
            stats_text = f"📈 **Trading Statistics** ({days} days)\n\n"
            
            stats_text += f"**Trade Summary:**\n"
            stats_text += f"• Total Trades: {stats['total_trades']}\n"
            stats_text += f"• Winning Trades: {stats['winning_trades']} 🟢\n"
            stats_text += f"• Losing Trades: {stats['losing_trades']} 🔴\n"
            stats_text += f"• Win Rate: {stats['win_rate']:.1f}%\n\n"
            
            stats_text += f"**Financial Performance:**\n"
            stats_text += f"• Total P&L: ${stats['total_profit']:.2f}\n"
            stats_text += f"• Average Win: ${stats['average_win']:.2f}\n"
            stats_text += f"• Average Loss: $-{stats['average_loss']:.2f}\n"
            stats_text += f"• Profit Factor: {stats['profit_factor']:.2f}\n\n"
            
            stats_text += f"**Streaks:**\n"
            stats_text += f"• Max Consecutive Wins: {stats['max_consecutive_wins']}\n"
            stats_text += f"• Max Consecutive Losses: {stats['max_consecutive_losses']}\n\n"
            
            # Get current balance and open trades
            balance = self._get_account_balance()
            open_trades = get_open_trades()
            
            stats_text += f"**Current Status:**\n"
            stats_text += f"• Account Balance: ${balance:.2f}\n"
            stats_text += f"• Open Trades: {len(open_trades)}\n"
            stats_text += f"• Mode: {self.current_mode.upper()}\n"
            
            keyboard = [
                [InlineKeyboardButton("📊 7 Days", callback_data="stats_7"),
                 InlineKeyboardButton("📊 30 Days", callback_data="stats_30")],
                [InlineKeyboardButton("💼 Positions", callback_data="positions")]
            ]
            reply_markup = InlineKeyboardMarkup(keyboard)
            
            if update.effective_message:
                await update.effective_message.reply_text(stats_text, parse_mode=ParseMode.MARKDOWN, reply_markup=reply_markup)
            
        except Exception as e:
            logger.error(f"Error in stats command: {e}")
            if update.effective_message:
                await update.effective_message.reply_text(f"❌ Error getting statistics: {e}")
    
    async def risk_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /risk command"""
        
        if not update.effective_user:
            return
            
        user_id = update.effective_user.id
        if not self.is_authorized(user_id):
            return
        
        args = context.args
        
        if args:
            try:
                new_risk = float(args[0])
                if 0.1 <= new_risk <= 5.0:
                    config.trading.RISK_PER_TRADE = new_risk
                    db.save_bot_setting("risk_per_trade", new_risk)
                    if update.message:
                        await update.message.reply_text(f"⚖️ Risk per trade set to {new_risk}%")
                else:
                    if update.message:
                        await update.message.reply_text("❌ Risk must be between 0.1% and 5.0%")
            except ValueError:
                if update.message:
                    await update.message.reply_text("❌ Invalid risk value. Use: /risk 1.5")
        else:
            # Show current risk settings
            risk_text = f"""
⚖️ **Risk Management Settings**

• Risk per Trade: {config.trading.RISK_PER_TRADE}%
• Max Daily Loss: {config.trading.MAX_DAILY_LOSS}%
• Max Concurrent Trades: {config.trading.MAX_CONCURRENT_TRADES}

**Usage:** `/risk 1.5` to set risk to 1.5%
            """
            if update.message:
                await update.message.reply_text(risk_text, parse_mode=ParseMode.MARKDOWN)
    
    async def mode_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /mode command"""
        
        if not update.effective_user:
            return
            
        user_id = update.effective_user.id
        if not self.is_authorized(user_id):
            return
        
        args = context.args
        
        if args:
            new_mode = args[0].lower()
            if new_mode == "signal":
                self.current_mode = new_mode
                config.bot.MODE = new_mode
                db.save_bot_setting("bot_mode", new_mode)
                if update.message:
                    await update.message.reply_text("🔧 Mode set to signal-only. Notifications will be sent for trading opportunities.")
            else:
                if update.message:
                    await update.message.reply_text("❌ Only signal mode is supported in cloud deployment. Use: /mode signal")
        else:
            mode_text = f"""
🔧 **Operation Mode**

Current Mode: **{self.current_mode.upper()}**

**Available Modes:**
• `signal` - Signal-only mode (notifications)

**Usage:** `/mode signal`
            """
            if update.message:
                await update.message.reply_text(mode_text, parse_mode=ParseMode.MARKDOWN)
    
    async def watch_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /watch command"""
        
        if not update.effective_user:
            return
            
        user_id = update.effective_user.id
        if not self.is_authorized(user_id):
            return
        
        self.live_announcements = not self.live_announcements
        db.save_bot_setting("live_announcements", self.live_announcements)
        
        status = "✅ ON" if self.live_announcements else "❌ OFF"
        if update.message:
            await update.message.reply_text(f"🔔 Live announcements: {status}")
    
    async def positions_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /positions command"""
        
        if not update.effective_user:
            return
            
        user_id = update.effective_user.id
        if not self.is_authorized(user_id):
            return
        
        try:
            # In signal mode, show simulated/tracked positions
            positions = get_open_trades()
            
            if not positions:
                if update.effective_message:
                    await update.effective_message.reply_text("💼 No tracked positions.")
                return
            
            positions_text = f"💼 **Tracked Positions: {len(positions)}**\n\n"
            
            for i, pos in enumerate(positions):
                pos_emoji = "🟢" if pos['order_type'] == 'buy' else "🔴"
                positions_text += f"{pos_emoji} **{pos['order_type'].upper()}** {pos['lot_size']} lots\n"
                positions_text += f"• Entry: ${pos['entry_price']:.2f}\n"
                positions_text += f"• SL: ${pos['stop_loss']:.2f}\n"
                positions_text += f"• TP: ${pos['take_profit']:.2f}\n"
                positions_text += f"• Status: {pos['status']}\n\n"
            
            if update.effective_message:
                await update.effective_message.reply_text(positions_text, parse_mode=ParseMode.MARKDOWN)
            
        except Exception as e:
            logger.error(f"Error in positions command: {e}")
            if update.effective_message:
                await update.effective_message.reply_text(f"❌ Error getting positions: {e}")
    
    async def balance_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /balance command"""
        
        if not update.effective_user:
            return
            
        user_id = update.effective_user.id
        if not self.is_authorized(user_id):
            return
        
        try:
            balance = self._get_account_balance()
            
            balance_text = f"""
💰 **Account Balance**

Balance: ${balance:.2f}
Mode: {self.current_mode.upper()}
Risk per Trade: {config.trading.RISK_PER_TRADE}%
Max Risk Amount: ${balance * config.trading.RISK_PER_TRADE / 100:.2f}
            """
            
            if update.effective_message:
                await update.effective_message.reply_text(balance_text, parse_mode=ParseMode.MARKDOWN)
            
        except Exception as e:
            logger.error(f"Error in balance command: {e}")
            if update.effective_message:
                await update.effective_message.reply_text(f"❌ Error getting balance: {e}")
    
    def _get_account_balance(self) -> float:
        """Get account balance for signal mode"""
        # For signal mode, use demo balance setting
        return db.get_bot_setting("demo_balance", 10000.0)
    
    async def callback_handler(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle inline keyboard callbacks"""
        
        query = update.callback_query
        if not query:
            return
            
        await query.answer()
        
        if not query.from_user:
            return
            
        user_id = query.from_user.id
        if not self.is_authorized(user_id):
            return
        
        if not query.data:
            return
            
        data = query.data
        
        if data == "zones":
            await self.zones_command(update, context)
        elif data == "scan_signals":
            await self.signals_command(update, context)
        elif data == "stats":
            await self.stats_command(update, context)
        elif data == "positions":
            await self.positions_command(update, context)
        elif data.startswith("stats_"):
            days = int(data.split("_")[1])
            context.args = [str(days)]
            await self.stats_command(update, context)
        elif data == "refresh_zones":
            if query.edit_message_text:
                await query.edit_message_text("🔄 Refreshing zones...")
            await self.zones_command(update, context)
    
    async def announcement_handler(self, message: str, message_type: str = "info"):
        """Send announcements to authorized users"""
        
        if not self.live_announcements:
            return
        
        emoji_map = {
            "info": "ℹ️",
            "signal": "⚡",
            "trade": "💰",
            "warning": "⚠️",
            "error": "❌"
        }
        
        formatted_message = f"{emoji_map.get(message_type, 'ℹ️')} {message}"
        
        for user_id in self.authorized_users:
            try:
                if self.application and self.application.bot:
                    await self.application.bot.send_message(
                        chat_id=user_id,
                        text=formatted_message,
                        parse_mode=ParseMode.MARKDOWN
                    )
            except Exception as e:
                logger.error(f"Error sending announcement to {user_id}: {e}")
    
    def run(self):
        """Run the trading bot"""
        
        if not config.bot.TELEGRAM_BOT_TOKEN:
            raise ValueError("TELEGRAM_BOT_TOKEN is required")
        
        # Create application
        self.application = Application.builder().token(config.bot.TELEGRAM_BOT_TOKEN).build()
        
        # Add handlers
        self.application.add_handler(CommandHandler("start", self.start_command))
        self.application.add_handler(CommandHandler("help", self.help_command))
        self.application.add_handler(CommandHandler("zones", self.zones_command))
        self.application.add_handler(CommandHandler("signals", self.signals_command))
        self.application.add_handler(CommandHandler("stats", self.stats_command))
        self.application.add_handler(CommandHandler("risk", self.risk_command))
        self.application.add_handler(CommandHandler("mode", self.mode_command))
        self.application.add_handler(CommandHandler("watch", self.watch_command))
        self.application.add_handler(CommandHandler("positions", self.positions_command))
        self.application.add_handler(CommandHandler("balance", self.balance_command))
        
        # Add callback handler
        self.application.add_handler(CallbackQueryHandler(self.callback_handler))
        
        # Initialize scheduler
        self.scheduler = TradingScheduler(self)
        
        logger.info("Trading bot started successfully in signal mode!")
        
        # Start the bot
        self.application.run_polling(allowed_updates=Update.ALL_TYPES)

if __name__ == "__main__":
    try:
        bot = TradingBot()
        bot.run()
    except KeyboardInterrupt:
        logger.info("Bot stopped by user")
    except Exception as e:
        logger.error(f"Bot error: {e}")
        raise