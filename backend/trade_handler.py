import MetaTrader5 as mt5
from datetime import datetime
import pandas as pd

# --- Explanation for Beginners ---
# What is this file?
# This is the "brain" of our trading bot. It contains all the functions that implement our
# specific trading strategy (Supply and Demand with confirmation).
#
# How does it work?
# 1. It fetches price data (candles) from MetaTrader 5.
# 2. It analyzes this data to find high-probability Supply and Demand zones.
# 3. When the price re-enters one of these zones, it looks for a confirmation signal (like an engulfing candle).
# 4. If a signal is found, it calculates the Stop Loss and Take Profit, and prepares the trade.
#
# This file DOES NOT execute trades directly or run on a schedule. It's a library of strategy
# functions that our other files (`trade_handler_check.py` and `app.py`) will use.

# --- Strategy Parameters ---
# These can be tuned later.
N_CANDLES = 300  # Number of candles to scan for zones.
ZONE_IMBALANCE_FACTOR = 2.0  # How much larger the explosive candle must be than the base candles.

def get_candles(symbol, timeframe, n_candles):
    """
    Fetches the latest N candles from the MT5 terminal.

    Args:
        symbol (str): The trading symbol (e.g., "EURUSD").
        timeframe (mt5.TIMEFRAME): The timeframe (e.g., mt5.TIMEFRAME_M15).
        n_candles (int): The number of candles to fetch.

    Returns:
        pd.DataFrame: A pandas DataFrame with the candle data, or None if it fails.
    """
    try:
        rates = mt5.copy_rates_from_pos(symbol, timeframe, 0, n_candles)
        if rates is None:
            print(f"Failed to get candle data for {symbol}. Error: {mt5.last_error()}")
            return None

        # Convert to pandas DataFrame for easier analysis
        candles = pd.DataFrame(rates)
        candles['time'] = pd.to_datetime(candles['time'], unit='s')
        return candles
    except Exception as e:
        print(f"An error occurred while fetching candles: {e}")
        return None

def find_supply_demand_zones(candles_df):
    """
    Analyzes candle data to find supply and demand zones.

    Args:
        candles_df (pd.DataFrame): DataFrame containing candle data.

    Returns:
        list: A list of dictionaries, where each dictionary represents a zone.
    """
    if candles_df is None or len(candles_df) < 5:
        return []

    zones = []

    for i in range(2, len(candles_df) - 2):
        # Pattern: Drop-Base-Rally (Demand Zone) or Rally-Base-Drop (Supply Zone)
        # We look for a small base candle(s) followed by a large, explosive candle.

        base_candle = candles_df.iloc[i]
        explosive_candle = candles_df.iloc[i+1]
        prev_candle = candles_df.iloc[i-1]

        base_candle_body = abs(base_candle['open'] - base_candle['close'])
        explosive_candle_body = abs(explosive_candle['open'] - explosive_candle['close'])

        # --- Rule: Explosive move must be significantly larger than the base candle ---
        if explosive_candle_body > base_candle_body * ZONE_IMBALANCE_FACTOR:

            # --- Identify Demand Zone (Price moved up explosively) ---
            # Pattern: Red candle, small base, big green candle
            if explosive_candle['close'] > explosive_candle['open'] and prev_candle['close'] < prev_candle['open']:
                zone = {
                    'type': 'demand',
                    'top': max(base_candle['open'], base_candle['close']),
                    'bottom': min(base_candle['open'], base_candle['close']),
                    'time_created': base_candle['time'],
                    'trades_opened': 0 # To avoid multiple trades in the same zone
                }
                zones.append(zone)

            # --- Identify Supply Zone (Price moved down explosively) ---
            # Pattern: Green candle, small base, big red candle
            if explosive_candle['close'] < explosive_candle['open'] and prev_candle['close'] > prev_candle['open']:
                zone = {
                    'type': 'supply',
                    'top': max(base_candle['open'], base_candle['close']),
                    'bottom': min(base_candle['open'], base_candle['close']),
                    'time_created': base_candle['time'],
                    'trades_opened': 0
                }
                zones.append(zone)

    # We only care about the most recent zones
    return zones[-10:] # Return the last 10 found zones to keep it manageable

def is_price_in_zone(price, zone):
    """Checks if the current price is inside a given zone."""
    return zone['bottom'] <= price <= zone['top']

def get_confirmation_signal(symbol, timeframe, zone):
    """
    Checks for a confirmation candle (e.g., engulfing) at the current price.
    This function would be called when the price retests a zone.
    """
    # Fetch the last 2 candles to check for a pattern
    candles = get_candles(symbol, timeframe, 2)
    if candles is None or len(candles) < 2:
        return None

    last_candle = candles.iloc[1]
    prev_candle = candles.iloc[0]

    # --- Confirmation for Demand Zone: Bullish Engulfing ---
    # Current candle is green, previous is red.
    # Current candle's body engulfs the previous candle's body.
    if zone['type'] == 'demand':
        if (last_candle['close'] > last_candle['open'] and
            prev_candle['close'] < prev_candle['open'] and
            last_candle['close'] > prev_candle['open'] and
            last_candle['open'] < prev_candle['close']):
            return 'buy'

    # --- Confirmation for Supply Zone: Bearish Engulfing ---
    # Current candle is red, previous is green.
    # Current candle's body engulfs the previous candle's body.
    if zone['type'] == 'supply':
        if (last_candle['close'] < last_candle['open'] and
            prev_candle['close'] > prev_candle['open'] and
            last_candle['open'] > prev_candle['close'] and
            last_candle['close'] < prev_candle['open']):
            return 'sell'

    return None

def calculate_trade_parameters(symbol, trade_type, entry_price, zone):
    """
    Calculates the Stop Loss and Take Profit for a trade.

    Returns:
        dict: A dictionary with sl and tp prices.
    """
    point = mt5.symbol_info(symbol).point

    if trade_type == 'buy':
        stop_loss = zone['bottom'] - (10 * point) # Place SL 10 points below the zone
        risk = entry_price - stop_loss
        take_profit = entry_price + (risk * 2) # 1:2 Risk/Reward Ratio

    elif trade_type == 'sell':
        stop_loss = zone['top'] + (10 * point) # Place SL 10 points above the zone
        risk = stop_loss - entry_price
        take_profit = entry_price - (risk * 2) # 1:2 Risk/Reward Ratio
    else:
        return None

    return {'sl': stop_loss, 'tp': take_profit}

def execute_trade(symbol, trade_type, lot_size, sl, tp):
    """
    Places a trade order with the MT5 terminal.

    NOTE: This is a simplified execution. A production system would have more
          robust error handling, slippage calculation, etc.
    """
    trade_request = {
        "action": mt5.TRADE_ACTION_DEAL,
        "symbol": symbol,
        "volume": lot_size,
        "type": mt5.ORDER_TYPE_BUY if trade_type == 'buy' else mt5.ORDER_TYPE_SELL,
        "price": mt5.symbol_info_tick(symbol).ask if trade_type == 'buy' else mt5.symbol_info_tick(symbol).bid,
        "sl": sl,
        "tp": tp,
        "magic": 234004, # A unique number to identify trades opened by this bot
        "comment": "S/D Bot Trade",
        "type_time": mt5.ORDER_TIME_GTC,
        "type_filling": mt5.ORDER_FILLING_IOC,
    }

    result = mt5.order_send(trade_request)

    if result.retcode != mt5.TRADE_RETCODE_DONE:
        print(f"Order send failed, retcode={result.retcode}")
        return None

    print(f"Trade executed successfully! Order ID: {result.order}")
    return result
