import schedule
import time
import MetaTrader5 as mt5
from datetime import datetime

# Import our custom modules
import auth
import trade_handler

# --- Explanation for Beginners ---
# What is this file?
# This is the active, running part of our bot. Its job is to run 24/7, check the markets
# every minute, and decide when to execute a trade based on the strategy logic from `trade_handler.py`.
#
# How does it work?
# 1. It uses the `schedule` library to create a loop that runs the `scan_markets` function every 60 seconds.
# 2. Inside `scan_markets`, it logs into MT5.
# 3. It iterates through a list of trading symbols you define (`SYMBOLS_TO_TRADE`).
# 4. For each symbol, it calls the functions from our `trade_handler.py` "brain" to find zones and check for signals.
# 5. If a valid trade setup is found, it executes the trade.
# 6. It logs out and waits for the next scheduled run.

# --- Bot Configuration ---
SYMBOLS_TO_TRADE = ["EURUSD", "XAUUSD"]
TIMEFRAME = mt5.TIMEFRAME_M15  # Main timeframe for analysis
LOT_SIZE = 0.1  # The lot size for each trade. Adjust based on your risk management.

# Import necessary for database integration
from flask import Flask
from database import db
from models import TradeHistory, BotLog

# --- Bot Configuration ---
SYMBOLS_TO_TRADE = ["EURUSD", "XAUUSD"]
TIMEFRAME = mt5.TIMEFRAME_M15  # Main timeframe for analysis
LOT_SIZE = 0.1  # The lot size for each trade. Adjust based on your risk management.

# --- App Context for Database ---
# To interact with the database, our script needs to know about the Flask application.
# We create a dummy app instance here just for that purpose.
app = Flask(__name__)
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///../trading_bot.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
db.init_app(app)

def log_message(level, message):
    """Saves a log message to the database."""
    with app.app_context():
        log = BotLog(level=level, message=message)
        db.session.add(log)
        db.session.commit()
    print(f"LOG [{level}]: {message}")

def scan_markets():
    """
    The main function that scans the market for trading opportunities.
    This function is scheduled to run every minute.
    """
    log_message('INFO', "--- Starting market scan ---")

    if not auth.login_to_mt5():
        log_message('ERROR', "Could not log in to MT5. Skipping this scan.")
        return

    with app.app_context():
        for symbol in SYMBOLS_TO_TRADE:
            log_message('INFO', f"Scanning symbol: {symbol}")

            # Check if there is already an open trade for this symbol to avoid duplicates
            open_trade = TradeHistory.query.filter_by(symbol=symbol, status='open').first()
            if open_trade:
                log_message('INFO', f"An open trade already exists for {symbol}. Skipping zone check.")
                continue

            candles = trade_handler.get_candles(symbol, TIMEFRAME, trade_handler.N_CANDLES)
            if candles is None:
                log_message('WARNING', f"Could not fetch candle data for {symbol}. Skipping.")
                continue

            found_zones = trade_handler.find_supply_demand_zones(candles)
            if not found_zones:
                # This is normal, so we don't log it to avoid spam.
                continue

            log_message('INFO', f"Found {len(found_zones)} potential zones for {symbol}.")

            current_price = candles.iloc[-1]['close']
            for zone in found_zones:
                if trade_handler.is_price_in_zone(current_price, zone):
                    log_message('INFO', f"Price {current_price} is inside a {zone['type']} zone for {symbol}: {zone['bottom']} - {zone['top']}")

                    signal = trade_handler.get_confirmation_signal(symbol, TIMEFRAME, zone)
                    if signal:
                        log_message('SUCCESS', f"CONFIRMATION SIGNAL FOUND: '{signal}' for {symbol}!")

                        trade_params = trade_handler.calculate_trade_parameters(symbol, signal, current_price, zone)
                        if trade_params:
                            log_message('INFO', f"Executing {signal} trade for {symbol} at {current_price} | SL: {trade_params['sl']}, TP: {trade_params['tp']}")

                            result = trade_handler.execute_trade(symbol, signal, LOT_SIZE, trade_params['sl'], trade_params['tp'])
                            if result:
                                # Save trade to database
                                new_trade = TradeHistory(
                                    symbol=symbol,
                                    trade_type=signal,
                                    lot_size=LOT_SIZE,
                                    entry_price=result.price,
                                    stop_loss=result.sl,
                                    take_profit=result.tp,
                                    status='open',
                                    mt5_order_id=result.order
                                )
                                db.session.add(new_trade)
                                db.session.commit()
                                log_message('SUCCESS', f"Trade executed and saved to DB. Order ID: {result.order}")
                            else:
                                log_message('ERROR', "Trade execution failed in MT5.")
                        break # Move to the next symbol after finding a trade

    auth.logout_from_mt5()
    log_message('INFO', "--- Scan complete ---")

# --- Main Execution Block ---
if __name__ == "__main__":
    with app.app_context():
        db.create_all() # Create database tables if they don't exist

    log_message('INFO', "Starting the trading bot scanner scheduler.")

    # Schedule the scan_markets function to run every 1 minute.
    schedule.every(1).minutes.do(scan_markets)

    print("Scheduler is running. Press Ctrl+C to stop.")

    while True:
        schedule.run_pending()
        time.sleep(1)
