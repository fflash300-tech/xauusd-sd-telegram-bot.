# Fully Automated Forex & XAUUSD Trading Bot

This project is a complete, full-stack, automated trading bot system designed for trading Forex pairs and XAUUSD on the MetaTrader 5 platform. It includes a Python backend for strategy and execution, a React web dashboard, and a React Native mobile app for monitoring and control.

This document provides a comprehensive guide to understanding, setting up, and deploying the entire system.

## Features

- **Backend:** Python with Flask for the API server.
- **Trading Strategy:** Supply & Demand zone trading with engulfing candle confirmation.
- **Instruments:** Trades Forex pairs and XAUUSD.
- **Timeframes:** Uses 15-minute timeframe for analysis.
- **Market Scanner:** Checks for opportunities every minute.
- **Database:** Uses SQLite to store trade history, logs, and bot status.
- **Web Frontend:** A React-based web dashboard to control the bot and monitor activity.
- **Mobile Frontend:** A React Native (Expo) mobile app for on-the-go control and monitoring.
- **Secure:** Handles broker credentials securely using environment variables.

---

## Technology Stack

- **Backend:**
  - Python 3
  - Flask (API Server)
  - MetaTrader5 (Broker Integration)
  - SQLAlchemy (Database ORM)
  - Schedule (Task Scheduling)
  - Waitress (Production WSGI Server)
- **Web Frontend:**
  - React.js
  - Axios (API Calls)
  - CSS for styling
- **Mobile Frontend:**
  - React Native (via Expo)
  - Axios (API Calls)
  - React Navigation
  - Expo Linear Gradient
- **Database:**
  - SQLite

---

## Project Structure

```
.
├── backend/            # All Python backend code
│   ├── app.py          # Main Flask API server
│   ├── auth.py         # MT5 authentication logic
│   ├── trade_handler.py # Core trading strategy logic
│   ├── trade_handler_check.py # The market scanner script
│   ├── database.py     # SQLAlchemy DB setup
│   ├── models.py       # Database table models
│   └── requirements.txt # Python dependencies
│
├── frontend/           # React Web Application
│   ├── src/
│   │   ├── components/ # Reusable UI components
│   │   └── App.js      # Main web app component
│   └── package.json
│
├── mobile/             # React Native Mobile Application
│   ├── screens/        # Login and Dashboard screens
│   ├── components/     # Reusable mobile UI components
│   └── App.js          # Main mobile app component (navigation)
│
└── README.md           # This file
```

---

## Setup and Installation

### Prerequisites

- **Python 3.8+** and `pip`.
- **Node.js and npm** (LTS version recommended).
- **MetaTrader 5 Desktop Terminal** installed on a Windows machine.
- **Expo Go App** on your iOS or Android device for testing the mobile app.

### 1. Backend Setup

1.  **Navigate to the backend directory:**
    ```bash
    cd backend
    ```
2.  **Install Python dependencies:**
    ```bash
    pip install -r requirements.txt
    ```
3.  **Configure Credentials:**
    - Rename the `.env.example` file to `.env`.
    - Open the `.env` file and enter your actual MT5 Login, Password, and Server name.

### 2. Frontend (Web App) Setup

1.  **Navigate to the frontend directory:**
    ```bash
    cd frontend
    ```
2.  **Install Node.js dependencies:**
    ```bash
    npm install
    ```

### 3. Frontend (Mobile App) Setup

1.  **Navigate to the mobile directory:**
    ```bash
    cd mobile
    ```
2.  **Install Node.js dependencies:**
    ```bash
    npm install
    ```

---

## Running the Application (Local Development)

To run the system, you need to have three separate terminal windows open.

### Terminal 1: Run the Backend API

```bash
# From the project root directory
python backend/app.py
```
- This will start the Flask server on `http://localhost:5000`.
- The first time it runs, it will also create the `trading_bot.db` database file in the root directory.

### Terminal 2: Run the Web Frontend

```bash
# From the project root directory
cd frontend
npm start
```
- This will start the React development server and should automatically open the web dashboard in your browser at `http://localhost:3000`.

### Terminal 3: Run the Mobile Frontend

```bash
# From the project root directory
cd mobile
npm start
```
- This will start the Expo development server and display a QR code in the terminal.
- Open the **Expo Go** app on your phone and scan the QR code to launch the mobile app.
- **Note:** For the mobile app to connect to your local backend, your phone and computer must be on the **same Wi-Fi network**. You may also need to change the API IP address in the mobile app code from `10.0.2.2` (for emulators) to your computer's local network IP (e.g., `192.168.1.10`).

---

## How to Use the Dashboards

1.  **Open the Web or Mobile App.**
2.  Click the **"Connect"** or **"Connect & Enter"** button. This verifies that the backend can log in to the MT5 terminal.
3.  Once on the dashboard, use the **"Start Bot"** button to launch the market scanner in the background.
4.  The dashboard will automatically update with the bot's status, any live trades, and new log messages.
5.  Use the **"Stop Bot"** button to terminate the market scanner.

---

## Deployment to a VPS (Advanced)

For the bot to run 24/7, you must deploy the backend to a server.

### Prerequisites for Deployment

- A **Windows-based Virtual Private Server (VPS)** is required because the `MetaTrader5` library needs the MT5 Desktop Terminal to be running.
- Install **Python** and **Node.js** on the VPS.
- Install the **MT5 Desktop Terminal** on the VPS and log in to your account.

### Backend Deployment Steps

1.  **Copy your entire project** to the VPS.
2.  **Set up the `.env` file** in the `backend` directory with your credentials.
3.  **Install dependencies** by running `pip install -r backend/requirements.txt`.
4.  **Run the API server using a production-grade server like Waitress:**
    ```bash
    # From the project root directory on the VPS
    waitress-serve --host=0.0.0.0 --port=5000 backend.app:app
    ```
    This will serve your Flask application in a way that is suitable for production.

### Frontend Access

You have two main options for accessing the frontend:

1.  **Local Frontend, Remote Backend (Easiest):**
    - Run the Web or Mobile app on your local machine/phone as usual.
    - In the frontend code (both web and mobile), change the API URL from `http://localhost:5000` to your VPS's public IP address (e.g., `http://YOUR_VPS_IP:5000`).
2.  **Deploy Frontend to VPS (More Complex):**
    - **For the web app:** Run `npm run build` in the `frontend` directory. This creates a `build` folder with static HTML/CSS/JS files. You would then need a web server like Nginx or Apache on your VPS to serve these files.
    - This setup is more advanced and requires web server configuration. The first option is recommended for simplicity.
