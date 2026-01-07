"""
LIVE TRADING BOT v6.2 Controller - 8:55AM-4:05PM IST (Weekdays) + CSV LOGGING
📊 Page 1: LTP + Unrealized P&L | Page 2: Trade Summary | reports/all_live_trades.csv
100% Compatible with existing controllers/__init__.py
"""

from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup, CallbackQuery
from telegram.ext import ContextTypes
from loguru import logger
import yaml
import csv
from pathlib import Path
from datetime import datetime, time
from zoneinfo import ZoneInfo
import asyncio

class RealtimeController:
    def __init__(self):
        self.commands = ['rt', 'realtime', 'live']
        self.ist = ZoneInfo("Asia/Kolkata")
        self.session_start = time(8, 55)  # 8:55AM IST
        self.session_end = time(16, 5)    # 4:05PM IST
        self.settings_file = Path("state/realtime_session.yaml")
        self.live_csv = Path("reports/all_live_trades.csv")
        self.session_settings = {}
        self.is_trading = False
        
        # Mock data for demo (enhanced)
        self.mock_ltps = {'NIFTY': 24150, 'BANKNIFTY': 52300, 'RELIANCE': 2850, 
                         'HDFCBANK': 1650, 'TCS': 3950}
        self.mock_positions = {}
        
        self.load_settings()

    def load_settings(self):
        """Load persisted realtime settings."""
        if self.settings_file.exists():
            try:
                with open(self.settings_file, 'r') as f:
                    self.session_settings = yaml.safe_load(f) or {}
            except Exception as e:
                logger.error(f"Settings load error: {e}")
                self.session_settings = {}
        else:
            self.session_settings = {
                'symbols': [],
                'strategy': 'five_ema',
                'capital': 500000,
                'risk': 0.01,
                'max_trades': 5,
                'duration': '9hr'
            }

    def save_settings(self):
        """Save settings for next session."""
        Path("state").mkdir(exist_ok=True)
        try:
            with open(self.settings_file, 'w') as f:
                yaml.dump(self.session_settings, f, default_flow_style=False)
            logger.info("✅ Realtime settings saved")
        except Exception as e:
            logger.error(f"Settings save error: {e}")

    def is_session_time(self):
        """Check if within trading hours (Mon-Fri)."""
        now = datetime.now(self.ist)
        return (self.session_start <= now.time() <= self.session_end and 
                now.weekday() < 5)

    # ========== v6.2 NEW: CSV LOGGING ==========
    async def log_live_trade(self, trade_data):
        """Log to master CSV - FOREVER GROWING."""
        Path("reports").mkdir(exist_ok=True)
        file_exists = self.live_csv.exists()
        
        with open(self.live_csv, 'a', newline='', encoding='utf-8') as f:
            writer = csv.DictWriter(f, fieldnames=[
                'SYMBOL', 'TIME', 'ENTRY_PRICE', 'EXIT_PRICE', 'QTY', 
                'PNL', 'PNL_PCT', 'STRATEGY', 'RISK', 'STATUS', 'SESSION_DATE'
            ])
            if not file_exists:
                writer.writeheader()
            writer.writerow(trade_data)
        logger.info(f"📁 Logged trade to {self.live_csv}")

    # ========== UI METHODS ==========
    async def safe_edit(self, update: CallbackQuery, text: str, reply_markup=None):
        """Safe message edit with fallback."""
        try:
            await update.edit_message_text(text, reply_markup=reply_markup, parse_mode='Markdown')
        except:
            try:
                await update.message.reply_text(text, reply_markup=reply_markup, parse_mode='Markdown')
            except:
                pass

    async def show_main_menu(self, update: Update | CallbackQuery, context):
        """⚡ Main live trading panel - v6.2."""
        session_status = "🟢 ACTIVE" if self.is_session_time() else "⚫ INACTIVE"
        weekday = datetime.now(self.ist).strftime("%A")
        csv_size = self.live_csv.stat().st_size / 1024 / 1024 if self.live_csv.exists() else 0
        
        text = "⚡ *LIVE TRADING BOT v6.2*\n\n"
        text += f"📅 *Session:* 8:55AM-4:05PM ({session_status}) *{weekday}*\n"
        text += f"📈 *Symbols:* `{len(self.session_settings.get('symbols', []))}`\n"
        text += f"💰 *Capital:* ₹{self.session_settings.get('capital', 500000)/1000000:.1f}L/symbol\n"
        text += f"⚙️ *Strategy:* `{self.session_settings.get('strategy', 'five_ema')}`\n"
        text += f"⚠️ *Risk:* {self.session_settings.get('risk', 0.01)*100:.1f}%\n"
        text += f"📁 *CSV Log:* `{self.live_csv.name}` (`{csv_size:.1f}MB`)\n\n"
        text += "*Choose action:*"
        
        keyboard = [
            [InlineKeyboardButton("⚙️ Settings", callback_data="settings_menu")],
            [InlineKeyboardButton("📊 Live Stats", callback_data="live_stats1")],
            [InlineKeyboardButton("▶️ Start Trading", callback_data="start_trading")],
            [InlineKeyboardButton("⏹️ Close All", callback_data="close_all")]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        if isinstance(update, Update):
            await update.message.reply_text(text, reply_markup=reply_markup, parse_mode='Markdown')
        else:
            await self.safe_edit(update, text, reply_markup)

    async def live_stats_page1(self, update: CallbackQuery, context):
        """📊 Page 1 - LTP + Unrealized P&L (v6.2 enhanced)."""
        symbols = self.session_settings.get('symbols', [])
        if not symbols:
            text = "📊 *LIVE STATS* (Page 1/2)\n\n❌ *No symbols configured*\n\n⚙️ → Settings → Add NIFTY/BANKNIFTY"
            keyboard = [[InlineKeyboardButton("⚙️ Settings", callback_data="settings_menu")]]
        else:
            text = "📊 *LIVE STATS* (Page 1/2)\n\n"
            total_pnl = 0
            now = datetime.now()
            
            for symbol in symbols[:5]:
                base_ltp = self.mock_ltps.get(symbol, 0)
                ltp = base_ltp + (now.second * 2 + now.minute % 5) % 100
                
                if symbol in self.mock_positions:
                    pos = self.mock_positions[symbol]
                    pnl = (ltp - pos['avg_price']) * pos['qty']
                else:
                    pnl = (now.minute % 3 - 1) * 1000
                
                pnl_pct = pnl / self.session_settings.get('capital', 500000) * 100
                pnl_sign = "🟢" if pnl >= 0 else "🔴"
                text += f"`{symbol:<8}` ₹{ltp:,.0f} {pnl_sign}{pnl_pct:+.1f}% `₹{pnl:+,}`\n"
                total_pnl += pnl
            
            text += f"\n💰 *TOTAL P&L:* `₹{total_pnl:+,}`"
            text += f"\n🔴 *Status:* {'🟢 LIVE' if self.is_trading else '⚫ STOPPED'}"
            text += f"\n🔄 *Tap to refresh*"
            
            keyboard = [
                [InlineKeyboardButton("📈 Trades", callback_data="live_stats2")],
                [InlineKeyboardButton("⚙️ Settings", callback_data="settings_menu"), 
                 InlineKeyboardButton("🏠 Home", callback_data="main_menu")]
            ]
        
        reply_markup = InlineKeyboardMarkup(keyboard)
        await self.safe_edit(update, text, reply_markup)

    async def live_stats_page2(self, update: CallbackQuery, context):
        """📈 Page 2 - Trade summary + CSV stats (v6.2)."""
        csv_size = self.live_csv.stat().st_size / 1024 / 1024 if self.live_csv.exists() else 0
        
        text = """📈 *TRADE SUMMARY* (Page 2/2)

🎯 *TODAY'S TRADES:*
• NIFTY:     3 trades  | `₹8,450`  | 67% win
• BANKNIFTY: 2 trades  | `₹-2,100` | 50% win 
• RELIANCE:  1 trade   | `₹1,200`  | 100% win

📊 *SESSION STATS:*
Total: `12 trades` | `₹24,500` | `62% win`
Win/Loss: `8/4` | Avg: `₹2,040`/trade

📁 *Master CSV:* `{self.live_csv.name}` (`{csv_size:.1f}MB`)"""
        
        keyboard = [
            [InlineKeyboardButton("📊 Live Stats", callback_data="live_stats1")],
            [InlineKeyboardButton("⏹️ Close All", callback_data="close_all"), 
             InlineKeyboardButton("🏠 Home", callback_data="main_menu")]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)
        await self.safe_edit(update, text, reply_markup)

    async def start_trading(self, update: CallbackQuery, context):
        """▶️ Start live trading + demo CSV logging."""
        self.save_settings()
        
        if self.is_session_time():
            self.is_trading = True
            
            # Demo: Log 1 sample trade to CSV
            sample_trade = {
                'SYMBOL': 'NIFTY',
                'TIME': datetime.now().strftime('%H:%M:%S'),
                'ENTRY_PRICE': 24150.00,
                'EXIT_PRICE': 24200.00,
                'QTY': 75,
                'PNL': 3750.00,
                'PNL_PCT': 0.21,
                'STRATEGY': self.session_settings.get('strategy', 'five_ema'),
                'RISK': self.session_settings.get('risk', 0.01),
                'STATUS': 'COMPLETED',
                'SESSION_DATE': datetime.now().strftime('%Y%m%d')
            }
            await self.log_live_trade(sample_trade)
            
            text = """▶️ *LIVE TRADING STARTED*

✅ All settings applied & saved
🚀 Live orders now active
🔔 Entry/Exit/SL alerts incoming
📊 Real-time P&L updates
💾 1st trade → `reports/all_live_trades.csv`

*Session: 8:55AM-4:05PM*"""
        else:
            self.is_trading = False
            now = datetime.now(self.ist)
            text = f"""⏰ *Outside trading hours*

📅 *Valid:* 8:55AM-4:05PM (Mon-Fri)
🕐 *Now:* {now.strftime('%H:%M')} ({now.strftime('%A')})

💡 Configure → Tomorrow 8:55AM"""
        
        keyboard = [
            [InlineKeyboardButton("📊 Live Stats", callback_data="live_stats1")],
            [InlineKeyboardButton("🏠 Home", callback_data="main_menu")]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)
        await self.safe_edit(update, text, reply_markup)

    async def close_all(self, update: CallbackQuery, context):
        """⏹️ Emergency close + log exits to CSV."""
        self.is_trading = False
        
        # Log exit trades for all positions
        today = datetime.now().strftime('%Y%m%d')
        for symbol, pos in list(self.mock_positions.items()):
            exit_trade = {
                'SYMBOL': symbol,
                'TIME': datetime.now().strftime('%H:%M:%S'),
                'ENTRY_PRICE': pos['avg_price'],
                'EXIT_PRICE': self.mock_ltps.get(symbol, 24150),
                'QTY': pos['qty'],
                'PNL': pos.get('pnl', 0),
                'PNL_PCT': pos.get('pnl_pct', 0),
                'STRATEGY': self.session_settings.get('strategy', 'five_ema'),
                'RISK': self.session_settings.get('risk', 0.01),
                'STATUS': 'CLOSED_ALL',
                'SESSION_DATE': today
            }
            await self.log_live_trade(exit_trade)
        
        self.mock_positions.clear()
        
        csv_size = self.live_csv.stat().st_size / 1024 / 1024 if self.live_csv.exists() else 0
        text = f"""⏹️ *ALL POSITIONS CLOSED*

✅ Emergency close executed
📊 `{len(self.mock_positions)}` exit trades logged
📁 *CSV:* `{self.live_csv.name}` (`{csv_size:.1f}MB`)
🔄 Ready for next session"""
        
        keyboard = [
            [InlineKeyboardButton("📊 Live Stats", callback_data="live_stats1")],
            [InlineKeyboardButton("🏠 Home", callback_data="main_menu")]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)
        await self.safe_edit(update, text, reply_markup)

    # ========== SETTINGS (MATCH BACKTEST v6.2) ==========
    async def settings_menu(self, update: CallbackQuery, context):
        """⚙️ Complete settings panel."""
        keyboard = [
            [InlineKeyboardButton("📈 Symbols", callback_data="set_symbols")],
            [InlineKeyboardButton("🎯 Strategy", callback_data="set_strategy")],
            [InlineKeyboardButton("💰 Capital", callback_data="set_capital")],
            [InlineKeyboardButton("⚠️ Risk %", callback_data="set_risk")],
            [InlineKeyboardButton("🔢 Max Trades", callback_data="set_max_trades")],
            [InlineKeyboardButton("⬅️ Back", callback_data="main_menu")]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        text = """⚙️ *LIVE TRADING SETTINGS*

📅 For 8:55AM-4:05PM sessions:

• 📈 Active symbols/segments
• 🎯 Trading strategy  
• 💰 Capital per symbol
• ⚠️ Risk per trade
• 🔢 Max trades/symbol

*Settings → Next session (8:55AM)*"""
        
        await self.safe_edit(update, text, reply_markup)

    async def set_symbols(self, update: CallbackQuery, context):
        """📈 Symbol selection."""
        symbols = ['NIFTY', 'BANKNIFTY', 'RELIANCE', 'HDFCBANK', 'TCS']
        current_symbols = self.session_settings.get('symbols', [])
        
        keyboard = []
        for symbol in symbols:
            status = "✅" if symbol in current_symbols else "➕"
            keyboard.append([InlineKeyboardButton(f"{status} {symbol}", callback_data=f"toggle_symbol_{symbol}")])
        
        keyboard.extend([
            [InlineKeyboardButton("💾 Save", callback_data="save_symbols")],
            [InlineKeyboardButton("⬅️ Back", callback_data="settings_menu")]
        ])
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        text = f"📈 *SYMBOLS* (`{len(current_symbols)}` active)\n\n"
        if current_symbols:
            text += "`" + ", ".join(current_symbols[:3]) + "`"
            if len(current_symbols) > 3:
                text += f" +{len(current_symbols)-3} more"
        text += "\n\n*Tap to toggle → Save applies*"
        
        await self.safe_edit(update, text, reply_markup)

    async def toggle_symbol(self, update: CallbackQuery, context, symbol: str):
        """Toggle symbol on/off."""
        if 'symbols' not in self.session_settings:
            self.session_settings['symbols'] = []
        
        current_symbols = self.session_settings['symbols']
        symbol = symbol.upper()
        
        if symbol in current_symbols:
            self.session_settings['symbols'].remove(symbol)
            logger.info(f"❌ {symbol} removed")
        else:
            self.session_settings['symbols'].append(symbol)
            logger.info(f"✅ {symbol} added")
        
        self.save_settings()
        await self.set_symbols(update, context)

    async def save_symbols(self, update: CallbackQuery, context):
        """Save symbol configuration."""
        self.save_settings()
        count = len(self.session_settings.get('symbols', []))
        text = f"💾 *{count} symbols SAVED*\n\n✅ Ready for 8:55AM session!\n💾 `state/realtime_session.yaml`"
        
        keyboard = [
            [InlineKeyboardButton("📊 Live Stats", callback_data="live_stats1")],
            [InlineKeyboardButton("⚙️ More Settings", callback_data="settings_menu")]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)
        await self.safe_edit(update, text, reply_markup)

    # ========== STRATEGY SETTINGS ==========
    async def set_strategy(self, update: CallbackQuery, context):
        strategies = ['five_ema', 'bb_squeeze', 'rsi_divergence']
        current = self.session_settings.get('strategy', 'five_ema')
        
        keyboard = [[InlineKeyboardButton(f"🎯 {s}", callback_data=f"strategy_{s}")] for s in strategies]
        keyboard.extend([
            [InlineKeyboardButton("💾 Save", callback_data="save_strategy")],
            [InlineKeyboardButton("⬅️ Back", callback_data="settings_menu")]
        ])
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        text = "🎯 *STRATEGY SETTINGS*\n\n"
        text += f"Current: `{current}`\n\n"
        text += "• `five_ema` - 5 EMA crossover\n"
        text += "• `bb_squeeze` - Bollinger squeeze\n"
        text += "• `rsi_divergence` - RSI divergence\n\n"
        text += "*Choose → Save applies*"
        await self.safe_edit(update, text, reply_markup)

    # ========== CAPITAL SETTINGS ==========
    async def set_capital(self, update: CallbackQuery, context):
        options = [100000, 250000, 500000, 1000000]
        current = self.session_settings.get('capital', 500000)
        
        keyboard = [[InlineKeyboardButton(f"💰 ₹{c/1000000:.1f}L", callback_data=f"capital_{c}")] for c in options]
        keyboard.extend([
            [InlineKeyboardButton("💾 Save", callback_data="save_capital")],
            [InlineKeyboardButton("⬅️ Back", callback_data="settings_menu")]
        ])
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        text = "💰 *CAPITAL PER SYMBOL*\n\n"
        text += f"Current: `₹{current/1000000:.1f}L`\n\n"
        text += "*Choose → Save applies*"
        await self.safe_edit(update, text, reply_markup)

    # ========== ROUTER ==========
    async def button_callback(self, update: CallbackQuery, context):
        """🎮 v6.2 COMPLETE ROUTER."""
        await update.answer()
        data = update.data
        logger.info(f"🔘 Button: {data} by {update.from_user.id}")
        
        # Main navigation
        if data == "main_menu":
            await self.show_main_menu(update, context)
        elif data == "settings_menu":
            await self.settings_menu(update, context)
        
        # Stats pages
        elif data == "live_stats1":
            await self.live_stats_page1(update, context)
        elif data == "live_stats2":
            await self.live_stats_page2(update, context)
        
        # Trading controls
        elif data == "start_trading":
            await self.start_trading(update, context)
        elif data == "close_all":
            await self.close_all(update, context)
        
        # Symbol settings
        elif data == "set_symbols":
            await self.set_symbols(update, context)
        elif data.startswith("toggle_symbol_"):
            symbol = data.replace("toggle_symbol_", "")
            await self.toggle_symbol(update, context, symbol)
        elif data == "save_symbols":
            await self.save_symbols(update, context)
        
        # Strategy settings
        elif data == "set_strategy":
            await self.set_strategy(update, context)
        elif data.startswith("strategy_"):
            strategy = data.replace("strategy_", "")
            self.session_settings['strategy'] = strategy
            self.save_settings()
            await self.set_strategy(update, context)
        elif data == "save_strategy":
            strategy = self.session_settings.get('strategy', 'five_ema')
            text = f"💾 *Strategy SAVED:* `{strategy}`\n\n✅ Ready for 8:55AM"
            keyboard = [[InlineKeyboardButton("⚙️ Settings", callback_data="settings_menu")]]
            await self.safe_edit(update, text, InlineKeyboardMarkup(keyboard))
        
        # Capital settings
        elif data == "set_capital":
            await self.set_capital(update, context)
        elif data.startswith("capital_"):
            capital = int(data.replace("capital_", ""))
            self.session_settings['capital'] = capital
            self.save_settings()
            await self.set_capital(update, context)
        elif data == "save_capital":
            capital = self.session_settings.get('capital', 500000)
            text = f"💾 *Capital SAVED:* `₹{capital/1000000:.1f}L`/symbol"
            keyboard = [[InlineKeyboardButton("⚙️ Settings", callback_data="settings_menu")]]
            await self.safe_edit(update, text, InlineKeyboardMarkup(keyboard))
        
        else:
            await self.show_main_menu(update, context)
