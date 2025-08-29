# 🚀 XAUUSD Trading Bot - Complete Setup Guide

## 📋 Prerequisites Checklist

Before starting, ensure you have:
- [ ] **Telegram account** for bot interface
- [ ] **Python 3.8+** installed on your system
- [ ] **Git** installed (for deployment)
- [ ] **Internet connection** for data feeds
- [ ] **MetaTrader 5** (only if using auto-trading mode)

## 🤖 Step 1: Create Your Telegram Bot

### Get Bot Token:
1. Open Telegram and message [@BotFather](https://t.me/BotFather)
2. Send `/newbot` command
3. Choose a name: `XAUUSD Trading Assistant`
4. Choose username: `your_xauusd_bot` (must end with 'bot')
5. **Save the bot token** (format: `123456789:ABCdefGHIjklMNOpqrsTUVwxyz`)

### Get Your User ID:
1. Message [@userinfobot](https://t.me/userinfobot) on Telegram
2. **Copy your User ID** (numeric value like `123456789`)

## ⚙️ Step 2: Local Configuration

### Create Environment File:
1. Copy `.env.example` to `.env`:
   ```bash
   copy .env.example .env
   ```

2. Edit `.env` with your values:
   ```env
   # === REQUIRED ===
   TELEGRAM_BOT_TOKEN=1234567890:ABCdefGHIjklMNOpqrsTUVwxyz
   AUTHORIZED_USERS=123456789
   
   # === RECOMMENDED FOR BEGINNERS ===
   BOT_MODE=signal
   DRY_RUN=true
   DATA_SOURCE=yfinance
   YF_SYMBOL=GC=F
   RISK_PER_TRADE=1.0
   MAX_DAILY_LOSS=5.0
   USE_ADX_FILTER=true
   LIVE_ANNOUNCEMENTS=true
   ```

### Install Dependencies:
```bash
pip install -r requirements.txt
```

## 🧪 Step 3: Test Locally

### Start the Bot:
```bash
python app.py
```

### Test Commands:
1. Open Telegram and find your bot
2. Send `/start` - should get welcome message
3. Try `/zones` - should detect supply/demand zones
4. Try `/signals` - should scan for trading signals
5. Use `/help` - view all commands

**If everything works locally, proceed to deployment!**

## 🌐 Step 4: Deploy to Cloud (Railway)

### Option A: Quick Deploy Button
[![Deploy on Railway](https://railway.app/button.svg)](https://railway.app/new)

### Option B: Manual Deployment

1. **Push to GitHub:**
   ```bash
   git init
   git add .
   git commit -m "Initial commit - XAUUSD trading bot"
   
   # Create repository on GitHub first, then:
   git remote add origin https://github.com/YOUR_USERNAME/xauusd-trading-bot.git
   git push -u origin main
   ```

2. **Deploy to Railway:**
   - Go to [railway.app](https://railway.app)
   - Sign up with GitHub
   - Click "Deploy from GitHub repo"
   - Select your repository
   - Railway will automatically detect Python and deploy

3. **Set Environment Variables:**
   In Railway dashboard, add these variables:
   ```
   TELEGRAM_BOT_TOKEN=your_bot_token_from_step1
   AUTHORIZED_USERS=your_user_id_from_step1
   BOT_MODE=signal
   DRY_RUN=false
   DATA_SOURCE=yfinance
   YF_SYMBOL=GC=F
   RISK_PER_TRADE=1.0
   MAX_DAILY_LOSS=5.0
   USE_ADX_FILTER=true
   LIVE_ANNOUNCEMENTS=true
   ```

4. **Deploy and Test:**
   - Railway will build and deploy automatically
   - Test your bot in Telegram
   - Your bot now runs 24/7 in the cloud!

## 📱 Step 5: Using Your Bot

### Basic Commands:
- `/start` - Initialize and show welcome
- `/zones` - View active Supply & Demand zones
- `/signals` - Get current trading signals
- `/stats` - View performance statistics
- `/help` - Show all commands

### Configuration Commands:
- `/risk 1.5` - Set risk to 1.5% per trade
- `/mode signal` - Signal-only mode (safe)
- `/watch` - Toggle live announcements

## 🎯 Trading Strategy Overview

### How It Works:
1. **Zone Detection (15m):** Finds Supply & Demand zones using rally-base-drop patterns
2. **Signal Generation (5m):** Confirms entries with engulfing patterns and momentum
3. **Risk Management:** 1% risk per trade, 3 staggered positions per signal
4. **Notifications:** Real-time alerts via Telegram

### Signal Types:
- **📈 BUY Signal:** Price enters demand zone with bullish confirmation
- **📉 SELL Signal:** Price enters supply zone with bearish confirmation
- **⚖️ Risk Details:** Position size, stop loss, take profit levels

## 🛡️ Safety Features

### Built-in Protection:
- **Daily Loss Limits:** Auto-stop at 5% daily loss
- **Dry Run Mode:** Test without real money
- **Position Limits:** Max 9 concurrent trades
- **Zone Invalidation:** Auto-close if structure breaks

### Important Notes:
- Start with `DRY_RUN=true` to test
- Use small risk (0.5-1%) initially
- Monitor performance with `/stats`
- Never risk more than you can afford to lose

## 🔧 Advanced Configuration

### For Auto-Trading (MT5 Mode):
1. Install MetaTrader 5
2. Enable algorithmic trading
3. Update `.env`:
   ```env
   BOT_MODE=mt5
   MT5_LOGIN=your_account
   MT5_PASSWORD=your_password
   MT5_SERVER=your_broker
   DRY_RUN=false
   ```

### Risk Adjustment:
- Conservative: `RISK_PER_TRADE=0.5`
- Moderate: `RISK_PER_TRADE=1.0`
- Aggressive: `RISK_PER_TRADE=2.0`

## 🆘 Troubleshooting

### Bot Not Responding:
- Check Railway deployment logs
- Verify environment variables
- Ensure bot token is correct

### No Zones/Signals:
- Check market hours (forex closed weekends)
- Verify data source connection
- Try adjusting `USE_ADX_FILTER=false`

### Connection Issues:
- Check internet connection
- Verify yfinance data access
- Restart bot if needed

## ✅ Success Checklist

- [ ] Bot responds to `/start` command
- [ ] `/zones` shows detected zones
- [ ] `/signals` generates trading signals
- [ ] Environment variables are set correctly
- [ ] Bot is deployed and running 24/7
- [ ] Receiving live trading notifications

## 🎉 You're Ready!

Your XAUUSD trading bot is now operational! It will:
- ✅ Scan for Supply & Demand zones every 5 minutes
- ✅ Generate trading signals when price hits zones
- ✅ Send real-time notifications to your Telegram
- ✅ Track performance and statistics
- ✅ Run continuously in the cloud

**Start trading smart with automated forex signals! 📈🚀**

---

**⚠️ Risk Warning:** Trading forex involves substantial risk. This bot is for educational purposes. Always use proper risk management and never invest more than you can afford to lose.