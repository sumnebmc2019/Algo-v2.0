#!/usr/bin/env python3
"""
LIVE TRADING BOT v6.0 - 8:55AM-4:05PM IST (Weekdays) 
⚙️ Settings → 📊 Live Stats → ▶️ Start → 📈 Trades → ⏹️ Close All
"""

import sys
sys.path.insert(0, '.')

import yaml
from pathlib import Path
from telegram.ext import Application, CommandHandler, CallbackQueryHandler, ContextTypes
from telegram import Update
from controllers.realtime import RealtimeController
from loguru import logger

def load_secrets():
    secrets_file = Path("config/secrets.yaml")
    if secrets_file.exists():
        try:
            with open(secrets_file, 'r') as f:
                config = yaml.safe_load(f)
                return config.get('secrets', {})
        except Exception as e:
            logger.error(f"Secrets load error: {e}")
            return None
    logger.error("❌ config/secrets.yaml NOT FOUND!")
    return None

secrets_data = load_secrets()
if not secrets_data:
    print("❌ ERROR: config/secrets.yaml missing!")
    sys.exit(1)

TOKEN = secrets_data['telegram']['realtime_bot_token']

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    controller = RealtimeController()
    await controller.show_main_menu(update, context)

async def button_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    controller = RealtimeController()
    query = update.callback_query
    if query:
        await controller.button_callback(query, context)

async def rt(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await start(update, context)

def main():
    logger.info("⚡ LIVE TRADING BOT v6.0 - 8:55AM-4:05PM IST (Weekdays)")
    
    if not TOKEN or TOKEN == "YOUR_REALTIME_TOKEN_HERE":
        print("❌ ERROR: Add realtime_bot_token to config/secrets.yaml")
        print("📝 BotFather: /newbot → @MyLiveTradingBot → Copy token")
        return
    
    app = Application.builder().token(TOKEN).build()
    
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("rt", rt))
    app.add_handler(CallbackQueryHandler(button_callback))
    
    logger.info("✅ LIVE BOT READY - Send /rt")
    print("⚡ LIVE TRADING BOT v6.0 READY!")
    print("📱 Send /rt → Live Trading Panel")
    print("🕐 Sessions: 8:55AM-4:05PM IST (Mon-Fri)")
    
    app.run_polling(drop_pending_updates=True)

if __name__ == "__main__":
    main()
