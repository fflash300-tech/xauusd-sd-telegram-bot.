# 🚂 Railway Deployment Guide

## Quick Deploy to Railway

[![Deploy on Railway](https://railway.app/button.svg)](https://railway.app/template/your-repo-here)

## Manual Railway Deployment

### Step 1: Prepare Your Repository

1. **Push your code to GitHub** (see main README.md for git commands)
2. **Ensure all required files are present**:
   - ✅ `requirements.txt`
   - ✅ `Procfile`
   - ✅ `railway.json`
   - ✅ `.env.example`
   - ✅ `app.py`

### Step 2: Railway Setup

1. **Sign up for Railway**: Go to [railway.app](https://railway.app)
2. **Connect your GitHub account**
3. **Create new project**: Click "New Project" → "Deploy from GitHub repo"
4. **Select your repository**: Choose `xauusd-sd-telegram-bot`

### Step 3: Configure Environment Variables

In your Railway dashboard, go to **Variables** tab and add:

```env
TELEGRAM_BOT_TOKEN=your_bot_token_here
AUTHORIZED_USERS=your_telegram_user_id_here
BOT_MODE=signal
DRY_RUN=true
LOG_LEVEL=INFO
```

### Step 4: Deploy and Monitor

1. **Deploy**: Railway will automatically build and deploy
2. **Check logs**: Go to "Deployments" tab to view logs
3. **Test**: Message your Telegram bot to ensure it's working

## Environment Variables Reference

### Required Variables

| Variable | Description | Example |
|----------|-------------|---------|
| `TELEGRAM_BOT_TOKEN` | Bot token from @BotFather | `123456789:ABCdef...` |
| `AUTHORIZED_USERS` | Comma-separated user IDs | `123456789,987654321` |

### Optional Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `BOT_MODE` | `signal` | `signal` or `mt5` |
| `DRY_RUN` | `true` | `true` for paper trading |
| `LOG_LEVEL` | `INFO` | `DEBUG`, `INFO`, `WARNING`, `ERROR` |
| `RISK_PER_TRADE` | `1.0` | Risk percentage per trade |
| `MAX_DAILY_LOSS` | `5.0` | Maximum daily loss percentage |

## Deployment Notes

### ✅ What's Included

- **Worker Process**: Runs continuously as background service
- **SQLite Database**: Persistent storage for trades and zones
- **Error Handling**: Automatic restarts on failure (max 10 retries)
- **Health Monitoring**: Built-in system health checks
- **Telegram Interface**: Full bot control via Telegram

### ⚠️ Important Notes

1. **Signal Mode Only**: This deployment runs in signal-only mode (no MT5 auto-trading)
2. **Database Persistence**: Database persists between deployments
3. **Timezone**: All times are in UTC
4. **Rate Limits**: Respects Telegram API rate limits
5. **Free Tier**: Railway provides $5/month free tier (should be sufficient)

### 🔧 Troubleshooting

**Bot not responding:**
1. Check Railway logs for errors
2. Verify `TELEGRAM_BOT_TOKEN` is correct
3. Ensure your user ID is in `AUTHORIZED_USERS`

**Permission errors:**
- Make sure you've added your Telegram user ID to `AUTHORIZED_USERS`

**Database issues:**
- Database resets are normal on redeployments
- Historical data will be rebuilt automatically

## Alternative: Render Deployment

If you prefer Render over Railway:

1. Go to [render.com](https://render.com)
2. Connect GitHub repository
3. Choose "Web Service"
4. Set build command: `pip install -r requirements.txt`
5. Set start command: `python app.py`
6. Add environment variables (same as Railway)

## Cost Estimates

### Railway
- **Free Tier**: $5/month credit (sufficient for small bot)
- **Pro**: $20/month for heavier usage

### Render  
- **Free Tier**: Limited hours, spins down after inactivity
- **Starter**: $7/month for always-on service

## Support

If you encounter deployment issues:

1. Check the logs in your hosting platform
2. Verify all environment variables are set correctly
3. Test locally first with the same configuration
4. Create an issue in the GitHub repository with deployment logs