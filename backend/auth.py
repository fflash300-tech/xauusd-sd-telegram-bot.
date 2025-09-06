import os
import MetaTrader5 as mt5
from dotenv import load_dotenv

# --- Explanation for Beginners ---
# What is this file?
# This `auth.py` file is responsible for one thing: securely connecting to your MetaTrader 5 account.
#
# How does it work?
# 1. It uses the `os` and `dotenv` libraries to load the credentials you stored in the `.env` file.
#    This is secure because your password is not written in the code itself.
# 2. It uses the `MetaTrader5` library (which we call `mt5`) to send those credentials to the
#    MT5 terminal application running on your computer.
#
# Key Functions:
# `login_to_mt5()`: This is the main function. It finds the MT5 terminal, initializes a connection,
#                  and then logs in. It will tell us if the login was successful.
# `logout_from_mt5()`: This function cleanly disconnects from the MT5 terminal.

def login_to_mt5():
    """
    Connects to the MetaTrader 5 terminal using credentials from the .env file.

    Returns:
        bool: True if login is successful, False otherwise.
    """
    # Load environment variables from .env file
    load_dotenv()

    # Get credentials from environment variables
    try:
        login_id = int(os.getenv("MT5_LOGIN"))
        password = os.getenv("MT5_PASSWORD")
        server = os.getenv("MT5_SERVER")
    except (ValueError, TypeError):
        print("Error: MT5 credentials not found or are invalid in the .env file.")
        print("Please ensure MT5_LOGIN, MT5_PASSWORD, and MT5_SERVER are set correctly.")
        return False

    # Initialize connection to the MetaTrader 5 terminal
    if not mt5.initialize(login=login_id, password=password, server=server):
        print(f"MT5 initialize() failed, error code = {mt5.last_error()}")
        mt5.shutdown()
        return False

    print("MetaTrader 5 connection initialized successfully.")

    # Login to the trade account
    authorized = mt5.login(login=login_id, password=password, server=server)
    if authorized:
        print(f"Logged in to account #{login_id} successfully.")
        # Display account information
        account_info = mt5.account_info()
        if account_info is not None:
            print(f"Balance: {account_info.balance} {account_info.currency}")
            print(f"Leverage: 1:{account_info.leverage}")
        return True
    else:
        print(f"Failed to login to account #{login_id}, error code: {mt5.last_error()}")
        mt5.shutdown()
        return False

def logout_from_mt5():
    """
    Shuts down the connection to the MetaTrader 5 terminal.
    """
    print("Shutting down MetaTrader 5 connection.")
    mt5.shutdown()

# Example of how to use these functions (for testing purposes)
# You would run `python backend/auth.py` in your terminal to test this.
# Note: This will only work on a Windows machine with the MT5 Terminal installed.
if __name__ == "__main__":
    print("Attempting to log in to MetaTrader 5...")

    # You must have your .env file in the `backend` directory with your credentials
    # for this test to work.
    if login_to_mt5():
        print("-" * 30)
        print("Login successful. Now logging out.")
        logout_from_mt5()
    else:
        print("-" * 30)
        print("Login failed. Please check your credentials in the .env file and ensure the MT5 terminal is running.")
