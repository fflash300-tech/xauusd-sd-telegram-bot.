# XAUUSD Trading Bot 🚀

**Production-ready forex trading system with pure Supply & Demand strategy and Telegram interface**

![License](https://img.shields.io/badge/license-MIT-blue.svg)
![Python](https://img.shields.io/badge/python-3.8%2B-blue.svg)
![Platform](https://img.shields.io/badge/platform-Windows%20%7C%20Linux%20%7C%20macOS-lightgrey.svg)

## 📊 Overview

This is a professional-grade XAUUSD (Gold) trading bot that implements a pure Supply & Demand strategy with entry confirmations. The bot can operate in two modes:

- **Signal Mode**: Sends trading notifications via Telegram
- **MT5 Mode**: Automatically executes trades in MetaTrader 5

### 🎯 Key Features

- **Pure Supply & Demand Strategy**: Rally-base-rally, drop-base-drop patterns
- **Multi-timeframe Analysis**: 15m for zones, 5m for entries  
- **Smart Risk Management**: 1-3 staggered trades per zone
- **Real-time Telegram Interface**: Full bot control via Telegram
- **Automated Execution**: Optional MetaTrader 5 integration
- **Comprehensive Analytics**: Performance tracking and statistics
- **Production Ready**: Logging, error handling, safety limits

## 🏗️ Architecture

```
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   Data Source   │    │  Zone Detector  │    │ Signal Generator│
│  (yFinance/MT5) │────│   (15m TF)      │────│    (5m TF)      │
└─────────────────┘    └─────────────────┘    └─────────────────┘
         │                        │                        │
         ▼                        ▼                        ▼
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│  Risk Manager   │    │   Telegram Bot  │    │ Trade Executor  │
│   (Position     │────│   (Interface)   │────│   (MT5/Signal)  │
│    Sizing)      │    │                 │    │                 │
└─────────────────┘    └─────────────────┘    └─────────────────┘
         │                        │                        │
         ▼                        ▼                        ▼
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   Database      │    │   Scheduler     │    │   Analytics     │
│  (SQLite)       │    │  (Background)   │    │ (Performance)   │
└─────────────────┘    └─────────────────┘    └─────────────────┘
```

## 🚀 Quick Start

### 1. Prerequisites

- Python 3.8 or higher
- Telegram account
- For auto-trading: MetaTrader 5 and broker account

### 2. Create Telegram Bot

1. Open Telegram and message [@BotFather](https://t.me/BotFather)
2. Send `/newbot` command
3. Choose a name for your bot (e.g., "My XAUUSD Bot")
4. Choose a username ending with 'bot' (e.g., "my_xauusd_trading_bot")
5. Copy the bot token (format: `123456789:ABCdefGHIjklMNOpqrsTUVwxyz`)

### 3. Get Your Telegram User ID

1. Message [@userinfobot](https://t.me/userinfobot) on Telegram
2. Copy your user ID (numeric value like `123456789`)

### 4. Installation

```bash
# Clone the repository
git clone https://github.com/yourusername/xauusd-trading-bot.git
cd xauusd-trading-bot/bot

# Create virtual environment
python -m venv venv

# Activate virtual environment
# Windows:
venv\Scripts\activate
# Linux/macOS:
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

### 5. Configuration

```bash
# Copy environment template
cp .env.example .env

# Edit configuration (use your favorite editor)
notepad .env  # Windows
nano .env     # Linux/macOS
```

**Minimum required configuration:**

```env
# Required
TELEGRAM_BOT_TOKEN=your_bot_token_from_botfather
AUTHORIZED_USERS=your_telegram_user_id

# Choose mode
BOT_MODE=signal  # or "mt5" for auto-trading
DRY_RUN=true     # Set to false for live trading
```

### 6. Run the Bot

```bash
# Start the bot
python app.py
```

### 7. Test the Bot

1. Open Telegram and find your bot
2. Send `/start` command
3. Use `/help` to see all available commands
4. Try `/zones` to see detected supply/demand zones

## 🚂 Deploy to Cloud (Railway)

**One-click deployment:**

[![Deploy on Railway](https://railway.app/button.svg)](https://railway.app/new/template?template=https%3A%2F%2Fgithub.com%2Ffflash300-tech%2Fxauusd-sd-telegram-bot)

**Manual deployment:**

1. **Push to GitHub**: Follow the git commands in the next section
2. **Deploy to Railway**: 
   - Go to [railway.app](https://railway.app)
   - Connect your GitHub account
   - Select "Deploy from GitHub repo"
   - Choose your repository
3. **Configure Environment Variables**:
   ```env
   TELEGRAM_BOT_TOKEN=your_bot_token
   AUTHORIZED_USERS=your_user_id
   BOT_MODE=signal
   DRY_RUN=true
   ```
4. **Deploy and test**: Your bot will be running 24/7 in the cloud!

📖 **Detailed deployment guide**: See [RAILWAY_DEPLOY.md](RAILWAY_DEPLOY.md)

## 📦 Push to GitHub

```bash
# Navigate to your bot directory
cd c:\sample\bot

# Initialize git (if not done)
git init

# Add all files
git add .

# Commit changes
git commit -m "Initial commit - XAUUSD trading bot"

# Add remote repository
git branch -M main
git remote add origin https://github.com/fflash300-tech/xauusd-sd-telegram-bot.git

# Push to GitHub
git push -u origin main
```

✅ **After pushing**: Your repository will be ready for Railway deployment!

## 📱 Telegram Commands

### Basic Commands

- `/start` - Initialize bot and show welcome message
- `/help` - Show detailed command guide  
- `/zones` - View active Supply & Demand zones
- `/signals` - Get current trading signals
- `/stats` - View trading performance statistics
- `/positions` - View open positions
- `/balance` - Check account balance

### Configuration Commands

- `/risk 1.5` - Set risk to 1.5% per trade
- `/mode signal` - Switch to signal-only mode
- `/mode mt5` - Switch to auto-trading mode
- `/watch` - Toggle live announcements on/off

### Advanced Commands

- `/stats 7` - Statistics for last 7 days
- `/reset_zone <ID>` - Reset zone to allow re-trading
- `/backtest` - Run strategy backtest (coming soon)

## 🎯 Trading Strategy

### Zone Detection (15m Timeframe)

**Supply Zones (Resistance):**
- Rally-Base-Drop pattern
- Drop-Base-Drop pattern

**Demand Zones (Support):**
- Drop-Base-Rally pattern  
- Rally-Base-Rally pattern

**Zone Classification:**
- **Major**: Fresh zones with strong departure (≥2 impulsive candles, ≥1.5 ATR departure)
- **Minor**: Weaker departure or previously tested zones

### Entry Confirmation (5m Timeframe)

**Required Confirmations:**
- Bullish/Bearish engulfing patterns
- Strong momentum candles (≥1.0 ATR range)
- Rejection wicks (≥50% of candle range)
- Optional: ADX filter (≥18 on 15m)

### Risk Management

**Position Sizing:**
- Default: 1% risk per trade (configurable)
- 3 staggered trades per valid signal
- Trade 1: TP = 1:2 R:R
- Trade 2: TP = 1:3 R:R  
- Trade 3: TP = Nearest opposite zone

**Safety Rules:**
- Stop loss beyond zone edge + 0.5 ATR buffer
- Maximum 5% daily loss limit
- Maximum 9 concurrent trades (3 zones × 3 trades)
- Each zone can only produce one trade set
- Auto-close on zone invalidation

## 🔧 Configuration Options

### Trading Parameters

```env
# Risk Management
RISK_PER_TRADE=1.0          # 1% risk per trade
MAX_DAILY_LOSS=5.0          # 5% max daily loss
MAX_CONCURRENT_TRADES=9     # Max simultaneous trades

# Strategy Settings
TIMEFRAME_ZONE=15m          # Zone detection timeframe
TIMEFRAME_ENTRY=5m          # Entry signal timeframe
LOOKBACK_CANDLES=300        # Candles to analyze for zones
USE_ADX_FILTER=true         # Enable/disable ADX filter
ADX_THRESHOLD=18.0          # Minimum ADX value

# Take Profit Ratios
TP1_RR=2.0                  # First take profit (2:1 R:R)
TP2_RR=3.0                  # Second take profit (3:1 R:R)
```

### Data Sources

**yFinance (Free):**
```env
DATA_SOURCE=yfinance
YF_SYMBOL=GC=F
```

**MetaTrader 5 (Accurate):**
```env
DATA_SOURCE=mt5
MT5_LOGIN=your_account_number
MT5_PASSWORD=your_password
MT5_SERVER=your_broker_server
```

## 🖥️ MetaTrader 5 Setup

### For Auto-Trading (MT5 Mode)

1. **Install MetaTrader 5**
   - Download from your broker or MetaQuotes
   - Install and login to your trading account

2. **Enable Algorithmic Trading**
   - In MT5: Tools → Options → Expert Advisors
   - Check "Allow algorithmic trading"
   - Check "Allow DLL imports"

3. **Configure the Bot**
   ```env
   BOT_MODE=mt5
   MT5_LOGIN=12345678
   MT5_PASSWORD=YourPassword
   MT5_SERVER=YourBroker-Server
   DRY_RUN=false
   ```

4. **Test Connection**
   - Start the bot
   - Use `/balance` command to verify connection
   - Use `/positions` to see if it can read your account

### Broker Requirements

- MetaTrader 5 platform support
- XAUUSD symbol available
- Algorithmic trading allowed
- API access enabled

## 🌐 Deployment Options

### Option A: Signal-Only Mode (Free Hosting)

**Recommended for beginners - runs anywhere, sends notifications only**

#### 1. Railway (Free Tier)

```bash
# Install Railway CLI
npm install -g @railway/cli

# Login and deploy
railway login
railway init
railway up
```

#### 2. Heroku (Free Tier)

```bash
# Install Heroku CLI
# Create Procfile
echo "worker: python app.py" > Procfile

# Deploy
heroku create your-bot-name
git add .
git commit -m "Initial commit"
git push heroku main
```

#### 3. Render (Free Tier)

1. Connect your GitHub repository
2. Create new Web Service
3. Set build command: `pip install -r requirements.txt`
4. Set start command: `python app.py`

### Option B: Auto-Trading Mode (VPS Required)

**For auto-trading - requires Windows VPS with MetaTrader 5**

#### Windows VPS Setup

1. **Get Windows VPS**
   - AWS EC2 Windows instance
   - Google Cloud Windows VM
   - DigitalOcean Windows Droplet
   - Vultr Windows instance

2. **Install Requirements**
   ```powershell
   # Install Python
   # Download from python.org and install
   
   # Install MetaTrader 5
   # Download from your broker
   
   # Clone and setup bot
   git clone https://github.com/yourusername/xauusd-trading-bot.git
   cd xauusd-trading-bot/bot
   pip install -r requirements.txt
   ```

3. **Configure as Windows Service**
   ```powershell
   # Install NSSM (Non-Sucking Service Manager)
   # Create service
   nssm install "XAUUSD Trading Bot"
   nssm set "XAUUSD Trading Bot" Application "C:\path\to\python.exe"
   nssm set "XAUUSD Trading Bot" AppParameters "C:\path\to\app.py"
   nssm set "XAUUSD Trading Bot" AppDirectory "C:\path\to\bot"
   nssm start "XAUUSD Trading Bot"
   ```

## 📊 Performance Monitoring

### Built-in Analytics

The bot provides comprehensive performance tracking:

- **Win Rate**: Percentage of profitable trades
- **Risk-Reward Ratios**: Average R:R per trade
- **Drawdown Analysis**: Maximum and current drawdown
- **Time Analysis**: Best/worst trading hours and days
- **Zone Performance**: Success rate by zone type/strength

### Real-time Statistics

```bash
# Get performance stats
/stats           # Last 30 days
/stats 7         # Last 7 days
/stats 90        # Last 90 days
```

### Export Data

The bot stores all data in SQLite database (`trading_data.db`):

- Trade history with full details
- Zone detection records  
- Signal generation logs
- Performance metrics

## 🧪 Backtesting

### Run Historical Tests

```python
from backtest import run_backtest

# Run backtest for specific period
results = run_backtest(
    start_date="2023-01-01",
    end_date="2023-12-31", 
    start_balance=10000
)

print(f"Total Return: {results['summary']['total_return']:.2f}%")
print(f"Win Rate: {results['trades']['win_rate']:.1f}%")
print(f"Max Drawdown: {results['summary']['max_drawdown']:.2f}%")
```

### Optimization Testing

```python
# Test different parameters
for risk in [0.5, 1.0, 1.5, 2.0]:
    config.trading.RISK_PER_TRADE = risk
    results = run_backtest("2023-01-01", "2023-12-31")
    print(f"Risk {risk}%: Return {results['summary']['total_return']:.2f}%")
```

## 🛡️ Safety Features

### Built-in Protection

- **Daily Loss Limits**: Automatic trading halt if daily loss exceeded
- **Position Limits**: Maximum concurrent trades enforcement
- **Zone Invalidation**: Auto-close trades if price breaks zone structure
- **Connection Monitoring**: Automatic reconnection on data/MT5 failures
- **Error Handling**: Comprehensive error catching and logging

### Dry Run Mode

Always test first with `DRY_RUN=true`:

```env
DRY_RUN=true  # No real trades placed
```

When satisfied with performance:

```env
DRY_RUN=false  # Enable live trading
```

## 🔍 Troubleshooting

### Common Issues

#### Bot Not Responding
```bash
# Check if bot is running
ps aux | grep python  # Linux/macOS
tasklist | findstr python  # Windows

# Check logs
tail -f trading_bot.log  # Linux/macOS
type trading_bot.log     # Windows
```

#### MT5 Connection Failed
```bash
# Verify MT5 is running
# Check credentials in .env file
# Ensure algorithmic trading is enabled
# Verify broker allows API access
```

#### No Zones Detected
```bash
# Check market hours
# Verify data source connection
# Ensure sufficient historical data
# Check LOOKBACK_CANDLES setting
```

#### Signals Not Generating
```bash
# Verify zones are detected first
# Check if price is near zones
# Verify confirmation parameters
# Check ADX filter if enabled
```

### Getting Help

1. **Check the logs** in `LOG_FILE` location
2. **Use `/help`** command in the bot
3. **Review configuration** in `.env` file
4. **Check market hours** - forex closed on weekends
5. **Verify permissions** - MT5 algorithmic trading enabled

## 📈 Performance Optimization

### For Better Results

1. **Start Conservative**
   ```env
   RISK_PER_TRADE=0.5
   MAX_DAILY_LOSS=2.0
   USE_ADX_FILTER=true
   ADX_THRESHOLD=20.0
   ```

2. **Monitor and Adjust**
   - Review `/stats` regularly
   - Adjust risk based on performance
   - Fine-tune confirmation parameters

3. **Focus on Major Zones**
   - Major zones have higher success rates
   - Consider filtering out minor zones in ranging markets

### Server Optimization

1. **Use SSD Storage** for database operations
2. **Ensure Stable Internet** for real-time data
3. **Monitor Resource Usage** - check CPU/memory
4. **Keep MT5 Updated** for API compatibility

## 📋 Roadmap

### Upcoming Features

- [ ] **Web Dashboard**: Browser-based control panel
- [ ] **Multiple Pairs**: Support for EUR/USD, GBP/USD, etc.
- [ ] **Advanced Filters**: News events, volatility filters
- [ ] **Machine Learning**: AI-enhanced signal detection
- [ ] **Portfolio Mode**: Trade multiple instruments simultaneously
- [ ] **Copy Trading**: Follow other successful strategies
- [ ] **Mobile App**: Native iOS/Android app

### Enhancements

- [ ] **Advanced Backtesting**: Walk-forward analysis
- [ ] **Risk Analytics**: VaR, CVaR calculations
- [ ] **Social Trading**: Share signals with community
- [ ] **Custom Indicators**: User-defined technical indicators
- [ ] **API Integration**: Third-party signal providers

## ⚠️ Disclaimer

**IMPORTANT RISK WARNING**

- Trading forex involves substantial risk of loss
- Past performance does not guarantee future results
- Never risk more than you can afford to lose
- This software is for educational purposes only
- The authors are not responsible for any losses
- Test thoroughly before live trading
- Use proper risk management

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## 🤝 Contributing

Contributions are welcome! Please feel free to submit a Pull Request.

### Development Setup

```bash
# Clone repository
git clone https://github.com/yourusername/xauusd-trading-bot.git
cd xauusd-trading-bot

# Create development environment
python -m venv venv
source venv/bin/activate  # Linux/macOS
venv\Scripts\activate     # Windows

# Install development dependencies
pip install -r requirements.txt
pip install pytest black flake8

# Run tests
pytest

# Format code
black .
flake8 .
```

## 📞 Support

- **GitHub Issues**: [Report bugs or request features](https://github.com/yourusername/xauusd-trading-bot/issues)
- **Discussions**: [Community discussions](https://github.com/yourusername/xauusd-trading-bot/discussions)
- **Wiki**: [Additional documentation](https://github.com/yourusername/xauusd-trading-bot/wiki)

## 🙏 Acknowledgments

- MetaQuotes for MetaTrader 5 Python API
- yfinance for free market data
- python-telegram-bot for Telegram integration
- The trading community for strategy insights

---

**Happy Trading! 🚀📈**

*Remember: The best strategy is the one you understand and can execute consistently with proper risk management.*