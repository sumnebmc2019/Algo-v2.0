#!/usr/bin/env python3
"""
BACKTEST BOT v5.1 - SESSION-DRIVEN (6AM-12PM IST)
⚙️ Settings → 📊 Stats → ▶️ Start Session → Trade Alerts → P&L Reports
Secrets from YOUR config/secrets.yaml → ZERO hardcoding
"""

import sys
sys.path.insert(0, '.')

import yaml
from pathlib import Path
from telegram.ext import (
    Application, 
    CommandHandler, 
    CallbackQueryHandler, 
    ContextTypes
)
from telegram import Update
from controllers.backtest import BacktestController
from loguru import logger

# ✅ LOAD YOUR config/secrets.yaml
def load_secrets():
    secrets_file = Path("config/secrets.yaml")
    if secrets_file.exists():
        try:
            with open(secrets_file, 'r') as f:
                config = yaml.safe_load(f)
                return config.get('secrets', {})
        except Exception as e:
            logger.error(f"❌ config/secrets.yaml error: {e}")
            return None
    logger.error("❌ config/secrets.yaml NOT FOUND!")
    return None

# ✅ Load secrets from YOUR YAML file
secrets_data = load_secrets()
if not secrets_data:
    print("❌ ERROR: config/secrets.yaml missing!")
    print("💡 Create config/secrets.yaml with your bot token")
    sys.exit(1)

TOKEN = secrets_data['telegram']['backtest_bot_token']
AUTHORIZED_USERS = secrets_data.get('authorized_users', [])

logger.info(f"✅ Token loaded: {TOKEN[:20]}...")

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """🏠 Show main session control panel."""
    controller = BacktestController()
    await controller.show_main_menu(update, context)

async def button_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """🎮 Route ALL button presses."""
    controller = BacktestController()
    query = update.callback_query
    if query:
        await controller.button_callback(query, context)

async def menu(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """🔄 Refresh main menu."""
    await start(update, context)

async def status(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """📊 Quick stats access."""
    controller = BacktestController()
    await controller._bt_status(update, context)

def main():
    """🚀 Production bot startup."""
    logger.info("🎯 BACKTEST BOT v5.1 - Session-driven (6AM-12PM IST)")
    
    # ✅ Validate secrets
    if not TOKEN or TOKEN == "YOUR_BACKTEST_TOKEN_HERE":
        print("❌ ERROR: Add your BotFather token to config/secrets.yaml")
        print("📝 config/secrets.yaml → secrets.telegram.backtest_bot_token")
        print("\n1. Telegram → @BotFather → /newbot")
        print("2. Copy token → Paste in config/secrets.yaml")
        return
    
    # ✅ Production application
    app = Application.builder().token(TOKEN).build()
    
    # ✅ Command handlers
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("menu", menu))
    app.add_handler(CommandHandler("status", status))
    app.add_handler(CommandHandler("bt", start))
    
    # ✅ BUTTONS - CORE INTERACTION!
    app.add_handler(CallbackQueryHandler(button_callback))
    
    # ✅ Production startup
    logger.info("✅ Bot initialized - Send /start or /bt")
    print("🎮 BACKTEST BOT v5.1 READY!")
    print("📱 Send /start → Session Control Panel")
    print("🕐 Sessions: 6AM-12PM IST")
    print("⚙️ Settings → Stats → Start → Trade Alerts → P&L")
    
    # ✅ Production polling
    app.run_polling(drop_pending_updates=True)

if __name__ == "__main__":
    main()
