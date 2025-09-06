import os
import subprocess
import signal
from flask import Flask, jsonify, request
from flask_migrate import Migrate
from flask_cors import CORS

# Import our custom modules
from database import db
from models import TradeHistory, BotLog, BotStatus
import auth

# --- Explanation for Beginners ---
# What is this file?
# This is the main backend server file. It creates a web server using Flask that will listen for
# requests from our frontend (the web or mobile app). This is the "API" we've been talking about.
#
# How does it work?
# 1. It creates a Flask web application instance.
# 2. It connects to our database using SQLAlchemy and sets up migrations with Flask-Migrate.
# 3. It defines several URL endpoints (e.g., /api/login, /api/start). When our frontend sends a
#    request to one of these URLs, the corresponding Python function is executed.
# 4. These functions handle the logic for starting/stopping the bot and retrieving its status
#    by interacting with our other modules and the database.
#
# Key Concepts:
# - `@app.route(...)`: This is a "decorator" that tells Flask which function to run for a given URL.
# - `jsonify`: A Flask function that converts Python dictionaries into a proper JSON format for the API response.
# - `subprocess`: A Python library that allows us to run other scripts (like our market scanner) as
#   separate processes. This is how we start the bot in the background.

# --- Flask App Initialization ---
app = Flask(__name__)
# Configure the database URI. We assume the db file is in the parent directory.
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///../trading_bot.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

# Initialize extensions
CORS(app) # This enables Cross-Origin Resource Sharing
db.init_app(app)
migrate = Migrate(app, db)

# --- Helper Functions ---
def set_status(key, value):
    """Sets a status key-value pair in the database."""
    status_obj = BotStatus.query.filter_by(key=key).first()
    if status_obj:
        status_obj.value = str(value)
    else:
        status_obj = BotStatus(key=key, value=str(value))
        db.session.add(status_obj)
    db.session.commit()

def get_status(key):
    """Gets a status value from the database."""
    status_obj = BotStatus.query.filter_by(key=key).first()
    return status_obj.value if status_obj else None

def log_message(level, message):
    """Saves a log message to the database."""
    log = BotLog(level=level, message=message)
    db.session.add(log)
    db.session.commit()

# --- API Endpoints ---

@app.route('/api/login', methods=['POST'])
def api_login():
    """
    API endpoint to log in to the MT5 terminal.
    For simplicity, this uses the credentials from the .env file.
    A real app might take credentials from the POST request body.
    """
    if auth.login_to_mt5():
        auth.logout_from_mt5() # Logout immediately, we just wanted to check credentials
        return jsonify({"status": "success", "message": "MT5 credentials are valid."})
    else:
        return jsonify({"status": "error", "message": "MT5 login failed. Check credentials and terminal."}), 400

@app.route('/api/start', methods=['POST'])
def start_bot():
    """
    Starts the market scanner script (`trade_handler_check.py`) as a background process.
    """
    bot_status = get_status('bot_status')
    if bot_status == 'running':
        return jsonify({"status": "error", "message": "Bot is already running."}), 400

    try:
        # We run the script using the same python interpreter that is running the Flask app.
        # `subprocess.Popen` starts the process in the background.
        process = subprocess.Popen(['python', '-m', 'backend.trade_handler_check'])

        # Store the process ID (PID) and status in the database
        set_status('bot_status', 'running')
        set_status('bot_pid', process.pid)

        log_message('SUCCESS', f"Bot started successfully with PID: {process.pid}")
        return jsonify({"status": "success", "message": "Bot started successfully.", "pid": process.pid})
    except Exception as e:
        log_message('ERROR', f"Failed to start bot: {e}")
        return jsonify({"status": "error", "message": f"Failed to start bot: {e}"}), 500

@app.route('/api/stop', methods=['POST'])
def stop_bot():
    """
    Stops the background market scanner process using its stored PID.
    """
    bot_status = get_status('bot_status')
    if bot_status != 'running':
        return jsonify({"status": "error", "message": "Bot is not currently running."}), 400

    pid_str = get_status('bot_pid')
    if not pid_str:
        return jsonify({"status": "error", "message": "Bot PID not found."}), 500

    try:
        pid = int(pid_str)
        # Use os.kill to send a SIGTERM signal to the process
        os.kill(pid, signal.SIGTERM)

        set_status('bot_status', 'stopped')
        set_status('bot_pid', '') # Clear the PID

        log_message('SUCCESS', f"Bot with PID {pid} stopped successfully.")
        return jsonify({"status": "success", "message": "Bot stopped successfully."})
    except ProcessLookupError:
        # This can happen if the process died unexpectedly.
        set_status('bot_status', 'stopped')
        set_status('bot_pid', '')
        log_message('WARNING', f"Bot process with PID {pid_str} not found. Marked as stopped.")
        return jsonify({"status": "warning", "message": "Bot process not found, but status cleared."})
    except Exception as e:
        log_message('ERROR', f"Failed to stop bot: {e}")
        return jsonify({"status": "error", "message": f"An error occurred while stopping the bot: {e}"}), 500

@app.route('/api/status', methods=['GET'])
def get_bot_status():
    """
    Retrieves the bot's status, recent trades, and logs from the database.
    """
    bot_status = get_status('bot_status') or 'stopped'

    # Get the last 10 open trades
    open_trades = TradeHistory.query.filter_by(status='open').order_by(TradeHistory.entry_time.desc()).limit(10).all()

    # Get the last 20 closed trades
    trade_history = TradeHistory.query.filter_by(status='closed').order_by(TradeHistory.exit_time.desc()).limit(20).all()

    # Get the last 50 log entries
    logs = BotLog.query.order_by(BotLog.timestamp.desc()).limit(50).all()

    # Convert SQLAlchemy objects to dictionaries for JSON serialization
    def trade_to_dict(trade):
        return {c.name: getattr(trade, c.name) for c in trade.__table__.columns}

    def log_to_dict(log):
        return {c.name: getattr(log, c.name) for c in log.__table__.columns}

    return jsonify({
        "status": "success",
        "bot_status": bot_status,
        "live_trades": [trade_to_dict(t) for t in open_trades],
        "trade_history": [trade_to_dict(t) for t in trade_history],
        "logs": [log_to_dict(l) for l in logs]
    })

# --- Main Execution Block ---
if __name__ == '__main__':
    # This block runs when you execute `python backend/app.py`
    # It's used for local development.
    with app.app_context():
        db.create_all() # Ensure all tables are created

    # `debug=True` enables auto-reloading when you save the file.
    app.run(debug=True, port=5000)
