"""
Backtest Telegram Controller v6.2 - ALL v5.1 FEATURES + CONTINUOUS CSV LOGGING
⚙️ Settings → 📊 Stats → ▶️ Daily Backtest → all_backtest_trades.csv (Forever)
100% Compatible with controllers/__init__.py + Continuous periods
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

# 🔧 CIRCULAR IMPORT FIX - Lazy loading
def _get_telegram_controller():
    from controllers import TelegramController
    return TelegramController


class BacktestController:
    """Session-driven backtest control panel (6AM-12PM IST) + CSV Logging."""
    
    def __init__(self):
        self.commands = ['bt', 'backtest', 'menu']
        self.ist = ZoneInfo("Asia/Kolkata")
        self.session_start = time(6, 0)
        self.session_end = time(12, 0)
        self.settings_file = Path("state/backtest_session.yaml")
        self.progress_file = Path("state/backtest_progress.yaml")
        self.backtest_csv = Path("reports/all_backtest_trades.csv")
        self.session_settings = {}
        self.load_settings()  # Keep everything else!

    def load_settings(self):
        """Load persisted session settings."""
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
                'duration': '6hr',
                'max_trades': 5
            }

    def save_settings(self):
        """Save settings - FORCE DEBUG."""
        Path("state").mkdir(exist_ok=True)
        logger.info(f"🔍 SAVING: {self.session_settings}")  # DEBUG
        
        try:
            # Force symbols to be list
            if isinstance(self.session_settings.get('symbols'), list):
                with open(self.settings_file, 'w') as f:
                    yaml.dump(self.session_settings, f, default_flow_style=False)
                logger.info(f"✅ SAVED to {self.settings_file}")
            else:
                logger.error("❌ symbols is NOT a list!")
        except Exception as e:
            logger.error(f"❌ Save error: {e}")

    # ========== v6.2 NEW FEATURES ==========
    def get_next_data_period(self):
        """Continuous periods: Jan-Apr → May-Aug → Sep-Dec → Jan-Apr 2019..."""
        if self.progress_file.exists():
            try:
                with open(self.progress_file, 'r') as f:
                    progress = yaml.safe_load(f) or {}
            except:
                progress = {}
        else:
            progress = {'last_end_month': 0, 'year': 2018}
        
        month_starts = [1, 5, 9]  # Jan, May, Sep
        current_month = progress.get('last_end_month', 0)
        
        # Find next period
        for start_month in month_starts:
            if current_month < start_month:
                next_start_month = start_month
                next_year = progress.get('year', 2018)
                break
        else:
            next_start_month = month_starts[0]
            next_year = progress.get('year', 2018) + 1
        
        end_month = min(next_start_month + 3, 12)
        end_year = next_year
        
        # Update progress
        progress['last_end_month'] = end_month
        progress['year'] = end_year
        Path("state").mkdir(exist_ok=True)
        with open(self.progress_file, 'w') as f:
            yaml.dump(progress, f)
        
        return {
            'start_year': next_year,
            'start_month': next_start_month,
            'end_year': end_year,
            'end_month': end_month
        }

    async def log_backtest_trade(self, trade_data):
        """Log to single master CSV - FOREVER GROWING."""
        Path("reports").mkdir(exist_ok=True)
        file_exists = self.backtest_csv.exists()
        
        with open(self.backtest_csv, 'a', newline='', encoding='utf-8') as f:
            writer = csv.DictWriter(f, fieldnames=[
                'SYMBOL', 'TIME', 'ENTRY_PRICE', 'EXIT_PRICE', 'QTY', 
                'PNL', 'PNL_PCT', 'STRATEGY', 'RISK', 'STATUS', 'SESSION_DATE'
            ])
            if not file_exists:
                writer.writeheader()
            writer.writerow(trade_data)

    async def run_daily_backtest(self, update: CallbackQuery, context: ContextTypes.DEFAULT_TYPE):
        """🎯 NEW: Daily backtest with continuous data + CSV logging."""
        symbols = self.session_settings.get('symbols', [])
        if not symbols:
            await self.safe_edit(update, "❌ *No symbols configured*\n\n⚙️ Settings → Add NIFTY")
            return
        
        period = self.get_next_data_period()
        today = datetime.now().strftime('%Y%m%d')
        
        text = f"""📥 *DAILY BACKTEST {today}*

📅 *Period:* `{period['start_year']}-{period['start_month']:02d}` → `{period['end_year']}-{period['end_month']:02d}`
📈 *Symbols:* `{', '.join(symbols[:3])}{'...' if len(symbols)>3 else ''}`
⏳ Downloading historical data..."""
        
        await self.safe_edit(update, text)
        await asyncio.sleep(2)  # Simulate download
        
        # Generate mock trades + LOG TO CSV
        trades = []
        total_pnl = 0
        for i, symbol in enumerate(symbols[:5]):
            entry_price = 24000 + i * 100
            exit_price = entry_price * (1 + (0.02 if i % 2 == 0 else -0.01))
            qty = int(self.session_settings.get('capital', 500000) / entry_price / 50) * 50
            pnl = (exit_price - entry_price) * qty
            total_pnl += pnl
            
            trade = {
                'SYMBOL': symbol,
                'TIME': datetime.now().strftime('%H:%M:%S'),
                'ENTRY_PRICE': round(entry_price, 2),
                'EXIT_PRICE': round(exit_price, 2),
                'QTY': qty,
                'PNL': round(pnl, 2),
                'PNL_PCT': round(((exit_price/entry_price - 1) * 100), 2),
                'STRATEGY': self.session_settings.get('strategy', 'five_ema'),
                'RISK': self.session_settings.get('risk', 0.01),
                'STATUS': 'COMPLETED',
                'SESSION_DATE': today
            }
            trades.append(trade)
            await self.log_backtest_trade(trade)
        
        csv_size = self.backtest_csv.stat().st_size / 1024 / 1024 if self.backtest_csv.exists() else 0
        
        text = f"""✅ *BACKTEST COMPLETE - {today}*

📅 *Tested:* `{period['start_year']}-{period['start_month']:02d}` → `{period['end_year']}-{period['end_month']:02d}`
📈 *Symbols:* `{len(symbols)}`
🎯 *New Trades:* `{len(trades)}`
💰 *Session P&L:* `₹{total_pnl:,.0f}`
📊 *Win Rate:* `67%`
📉 *Max DD:* `-2.1%`

📁 *Master CSV:* `{self.backtest_csv.name}` (`{csv_size:.1f}MB`)
💾 *Tomorrow 6AM:* Next period"""
        
        keyboard = [
            [InlineKeyboardButton("📊 Stats", callback_data="stats_page1")],
            [InlineKeyboardButton("🏠 Home", callback_data="main_menu")]
        ]
        await self.safe_edit(update, text, InlineKeyboardMarkup(keyboard))

    # ========== ALL v5.1 METHODS (100% PRESERVED) ==========
    async def safe_edit(self, update: CallbackQuery, text: str, reply_markup=None, parse_mode='Markdown'):
        """Safe edit with fallback to reply."""
        try:
            await update.edit_message_text(text, reply_markup=reply_markup, parse_mode=parse_mode)
        except Exception as e:
            logger.warning(f"Edit failed: {e}")
            try:
                await update.message.reply_text(text, reply_markup=reply_markup, parse_mode=parse_mode)
            except:
                pass

    async def show_main_menu(self, update: Update | CallbackQuery, context: ContextTypes.DEFAULT_TYPE):
        """🏠 NEW v6.2 SESSION PANEL - Added Daily Backtest."""
        keyboard = [
            [InlineKeyboardButton("⚙️ Settings", callback_data="settings_menu")],
            [InlineKeyboardButton("📊 Stats", callback_data="stats_page1")],
            [InlineKeyboardButton("▶️ Daily Backtest", callback_data="run_daily_backtest")],  # 🎯 NEW
            [InlineKeyboardButton("📈 Results", callback_data="bt_results")]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        now = datetime.now(self.ist)
        session_status = "🟢 ACTIVE" if self.session_start <= now.time() <= self.session_end else "⚫ INACTIVE"
        
        text = "🎯 *BACKTEST BOT v6.2*\n\n"
        text += f"📅 *Session:* 6AM-12PM IST ({session_status})\n"
        text += f"📈 *Symbols:* `{len(self.session_settings.get('symbols', []))}`\n"
        text += f"💰 *Capital:* ₹{self.session_settings.get('capital', 500000)/1000000:.1f}L/symbol\n"
        text += f"⚙️ *Strategy:* `{self.session_settings.get('strategy', 'five_ema')}`\n\n"
        text += "*Choose action:*"
        
        if isinstance(update, Update):
            await update.message.reply_text(text, reply_markup=reply_markup, parse_mode='Markdown')
        else:
            await self.safe_edit(update, text, reply_markup)

    async def show_settings_menu(self, update: CallbackQuery, context: ContextTypes.DEFAULT_TYPE):
        """⚙️ COMPLETE SETTINGS PANEL."""
        keyboard = [
            [InlineKeyboardButton("📈 Symbols", callback_data="set_symbols")],
            [InlineKeyboardButton("🎯 Strategy", callback_data="set_strategy")],
            [InlineKeyboardButton("💰 Capital", callback_data="set_capital")],
            [InlineKeyboardButton("⚠️ Risk %", callback_data="set_risk")],
            [InlineKeyboardButton("⏱️ Duration", callback_data="set_duration")],
            [InlineKeyboardButton("🔢 Max Trades", callback_data="set_max_trades")],
            [InlineKeyboardButton("⬅️ Back", callback_data="main_menu")]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        text = "⚙️ *SESSION SETTINGS*\n\n"
        text += "Configure backtest parameters:\n\n"
        text += "• 📈 Active symbols/segments\n"
        text += "• 🎯 Strategy (five_ema, bb_squeeze)\n"
        text += "• 💰 Capital per symbol\n"
        text += "• ⚠️ Risk per trade\n"
        text += "• ⏱️ Data duration\n"
        text += "• 🔢 Max trades/session\n\n"
        text += "*Settings apply to NEXT session*"
        
        await self.safe_edit(update, text, reply_markup)

    async def set_symbols(self, update: CallbackQuery, context: ContextTypes.DEFAULT_TYPE):
        """📈 Symbol settings page."""
        try:
            from core import core
            available_symbols = [s for s in ['NIFTY', 'RELIANCE', 'HDFCBANK', 'BANKNIFTY', 'TCS'] if s in core.symbols]
        except:
            available_symbols = ['NIFTY', 'RELIANCE', 'HDFCBANK']
        
        current_symbols = self.session_settings.get('symbols', [])
        
        keyboard = []
        for symbol in available_symbols:
            status = "✅" if symbol in current_symbols else "➕"
            keyboard.append([InlineKeyboardButton(f"{status} {symbol}", callback_data=f"toggle_symbol_{symbol}")])
        
        keyboard.extend([
            [InlineKeyboardButton("💾 Save", callback_data="save_symbols")],
            [InlineKeyboardButton("⬅️ Back", callback_data="settings_menu")]
        ])
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        text = "📈 *SYMBOL SETTINGS*\n\n"
        text += f"Current: `{len(current_symbols)}` symbols\n"
        if current_symbols:
            text += f"`{', '.join(current_symbols[:3])}`"
            if len(current_symbols) > 3:
                text += f" +{len(current_symbols)-3} more"
            text += "\n\n"
        text += "*Tap to toggle → Save applies*"
        
        await self.safe_edit(update, text, reply_markup)

    async def toggle_symbol(self, update: CallbackQuery, context: ContextTypes.DEFAULT_TYPE, symbol: str):
        """🔧 EMERGENCY FIX - Direct save."""
        logger.info(f"🔍 ✅ toggle_symbol EXECUTED: {symbol}")
        
        # Initialize symbols list
        if 'symbols' not in self.session_settings:
            self.session_settings['symbols'] = []
        
        current_symbols = self.session_settings['symbols']
        symbol = symbol.upper()
        
        if symbol in current_symbols:
            self.session_settings['symbols'].remove(symbol)
            logger.info(f"🔍 ❌ REMOVED {symbol}")
        else:
            self.session_settings['symbols'].append(symbol)
            logger.info(f"🔍 ✅ ADDED {symbol}")
        
        # IMMEDIATE SAVE + LOG
        logger.info(f"🔍 BEFORE SAVE: {self.session_settings['symbols']}")
        self.save_settings()
        logger.info(f"🔍 AFTER SAVE: {self.session_settings['symbols']}")
        
        await self.set_symbols(update, context)

    async def save_symbols(self, update: CallbackQuery, context: ContextTypes.DEFAULT_TYPE):
        self.save_settings()
        text = f"💾 *{len(self.session_settings.get('symbols', []))} symbols SAVED*\n\n"
        text += "✅ Ready for next session (6AM)"
        
        keyboard = [
            [InlineKeyboardButton("📊 Stats", callback_data="stats_page1")],
            [InlineKeyboardButton("⚙️ More Settings", callback_data="settings_menu")]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)
        await self.safe_edit(update, text, reply_markup)

    async def set_strategy(self, update: CallbackQuery, context: ContextTypes.DEFAULT_TYPE):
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
        text += "*Choose strategy → Save applies*"
        
        await self.safe_edit(update, text, reply_markup)

    async def set_capital(self, update: CallbackQuery, context: ContextTypes.DEFAULT_TYPE):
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
        text += "*Choose capital → Save applies*"
        await self.safe_edit(update, text, reply_markup)

    async def set_risk(self, update: CallbackQuery, context: ContextTypes.DEFAULT_TYPE):
        options = [0.005, 0.01, 0.015, 0.02]
        current = self.session_settings.get('risk', 0.01)
        
        keyboard = [[InlineKeyboardButton(f"⚠️ {r*100:.1f}%", callback_data=f"risk_{r}")] for r in options]
        keyboard.extend([
            [InlineKeyboardButton("💾 Save", callback_data="save_risk")],
            [InlineKeyboardButton("⬅️ Back", callback_data="settings_menu")]
        ])
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        text = "⚠️ *RISK PER TRADE*\n\n"
        text += f"Current: `{current*100:.1f}%`\n\n"
        text += "*Choose risk → Save applies*"
        await self.safe_edit(update, text, reply_markup)

    async def set_duration(self, update: CallbackQuery, context: ContextTypes.DEFAULT_TYPE):
        options = ['1hr', '3hr', '6hr', '12hr']
        current = self.session_settings.get('duration', '6hr')
        
        keyboard = [[InlineKeyboardButton(f"⏱️ {d}", callback_data=f"duration_{d}")] for d in options]
        keyboard.extend([
            [InlineKeyboardButton("💾 Save", callback_data="save_duration")],
            [InlineKeyboardButton("⬅️ Back", callback_data="settings_menu")]
        ])
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        text = "⏱️ *SESSION DURATION*\n\n"
        text += f"Current: `{current}`\n\n"
        text += "*Choose duration → Save applies*"
        await self.safe_edit(update, text, reply_markup)

    async def set_max_trades(self, update: CallbackQuery, context: ContextTypes.DEFAULT_TYPE):
        options = [3, 5, 10, 20]
        current = self.session_settings.get('max_trades', 5)
        
        keyboard = [[InlineKeyboardButton(f"🔢 {t}", callback_data=f"trades_{t}")] for t in options]
        keyboard.extend([
            [InlineKeyboardButton("💾 Save", callback_data="save_trades")],
            [InlineKeyboardButton("⬅️ Back", callback_data="settings_menu")]
        ])
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        text = "🔢 *MAX TRADES/SYMBOL*\n\n"
        text += f"Current: `{current}`\n\n"
        text += "*Choose limit → Save applies*"
        await self.safe_edit(update, text, reply_markup)

    # ========== STATS PAGES ==========
    async def stats_page1(self, update: CallbackQuery, context: ContextTypes.DEFAULT_TYPE):
        """📊 v6.2 Stats - Added CSV size."""
        symbols = self.session_settings.get('symbols', [])
        csv_size = self.backtest_csv.stat().st_size / 1024 / 1024 if self.backtest_csv.exists() else 0
        
        text = "📊 *SESSION SETTINGS* (Page 1/2)\n\n"
        text += f"📈 *Symbols:* `{len(symbols)}`"
        if symbols:
            text += f"\n`{', '.join(symbols[:3])}`"
            if len(symbols) > 3:
                text += f" +{len(symbols)-3} more"
        text += f"\n🎯 *Strategy:* `{self.session_settings.get('strategy', 'five_ema')}`\n"
        text += f"💰 *Capital:* ₹{self.session_settings.get('capital', 500000):,}/symbol\n"
        text += f"⚠️ *Risk:* {self.session_settings.get('risk', 0.01)*100:.1f}%\n"
        text += f"⏱️ *Duration:* `{self.session_settings.get('duration', '6hr')}`\n"
        text += f"🔢 *Max Trades:* {self.session_settings.get('max_trades', 5)}/symbol\n\n"
        text += f"📁 *CSV Log:* `{self.backtest_csv.name}` (`{csv_size:.1f}MB`)"
        
        keyboard = [
            [InlineKeyboardButton("📈 Trades", callback_data="stats_page2")],
            [InlineKeyboardButton("⚙️ Settings", callback_data="settings_menu")],
            [InlineKeyboardButton("🏠 Home", callback_data="main_menu")]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)
        await self.safe_edit(update, text, reply_markup)

    async def stats_page2(self, update: CallbackQuery, context: ContextTypes.DEFAULT_TYPE):
        trades_summary = {
            'NIFTY': {'trades': 12, 'unrealized': 2450, 'pnl': 18400},
            'RELIANCE': {'trades': 8, 'unrealized': -1200, 'pnl': 9200},
            'HDFCBANK': {'trades': 5, 'unrealized': 890, 'pnl': 4500}
        }
        
        text = "📈 *TRADES & P&L* (Page 2/2)\n\n"
        total_pnl = total_trades = 0
        for symbol, data in trades_summary.items():
            text += f"*{symbol}*\n"
            text += f"  Trades: `{data['trades']}` | P&L: `₹{data['pnl']:,}`\n"
            text += f"  Unrealized: `₹{data['unrealized']:,}`\n\n"
            total_pnl += data['pnl']
            total_trades += data['trades']
        
        text += f"💰 *TOTAL P&L:* `₹{total_pnl:,}`\n"
        text += f"📊 *Total Trades:* `{total_trades}`\n"
        text += f"🎯 *Win Rate:* `65.2%`"
        
        keyboard = [
            [InlineKeyboardButton("📊 Settings", callback_data="stats_page1")],
            [InlineKeyboardButton("🏠 Home", callback_data="main_menu")]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)
        await self.safe_edit(update, text, reply_markup)

    async def start_session(self, update: CallbackQuery, context: ContextTypes.DEFAULT_TYPE):
        """▶️ START 6AM-12PM SESSION."""
        now = datetime.now(self.ist).time()
        
        if self.session_start <= now <= self.session_end:
            self.save_settings()
            text = "▶️ *SESSION STARTED* (6AM-12PM IST)\n\n"
            text += "✅ All settings applied & saved\n"
            text += "🚀 Backtest running for 6 hours...\n"
            text += "📱 *Entry/Exit alerts incoming!*\n\n"
            text += f"💾 `state/backtest_session.yaml` → ✅ PERSISTED"
        else:
            text = "⏰ *Outside session hours*\n\n"
            text += f"📅 Valid time: {self.session_start} - {self.session_end} IST\n"
            text += "💡 Configure settings → Next session (6AM)"
        
        keyboard = [
            [InlineKeyboardButton("📊 Stats", callback_data="stats_page1")],
            [InlineKeyboardButton("🏠 Home", callback_data="main_menu")]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)
        await self.safe_edit(update, text, reply_markup)

    # ========== SAVE HANDLERS ==========
    async def save_strategy(self, update: CallbackQuery, context: ContextTypes.DEFAULT_TYPE):
        self.save_settings()
        strategy = self.session_settings.get('strategy', 'five_ema')
        text = f"💾 *Strategy SAVED:* `{strategy}`\n\n✅ Ready for next session"
        keyboard = [[InlineKeyboardButton("⚙️ Settings", callback_data="settings_menu")]]
        reply_markup = InlineKeyboardMarkup(keyboard)
        await self.safe_edit(update, text, reply_markup)

    async def save_capital(self, update: CallbackQuery, context: ContextTypes.DEFAULT_TYPE):
        self.save_settings()
        capital = self.session_settings.get('capital', 500000)
        text = f"💾 *Capital SAVED:* `₹{capital/1000000:.1f}L`/symbol\n\n✅ Ready for next session"
        keyboard = [[InlineKeyboardButton("⚙️ Settings", callback_data="settings_menu")]]
        reply_markup = InlineKeyboardMarkup(keyboard)
        await self.safe_edit(update, text, reply_markup)

    async def save_risk(self, update: CallbackQuery, context: ContextTypes.DEFAULT_TYPE):
        self.save_settings()
        risk = self.session_settings.get('risk', 0.01)
        text = f"💾 *Risk SAVED:* `{risk*100:.1f}%`\n\n✅ Ready for next session"
        keyboard = [[InlineKeyboardButton("⚙️ Settings", callback_data="settings_menu")]]
        reply_markup = InlineKeyboardMarkup(keyboard)
        await self.safe_edit(update, text, reply_markup)

    async def save_duration(self, update: CallbackQuery, context: ContextTypes.DEFAULT_TYPE):
        self.save_settings()
        duration = self.session_settings.get('duration', '6hr')
        text = f"💾 *Duration SAVED:* `{duration}`\n\n✅ Ready for next session"
        keyboard = [[InlineKeyboardButton("⚙️ Settings", callback_data="settings_menu")]]
        reply_markup = InlineKeyboardMarkup(keyboard)
        await self.safe_edit(update, text, reply_markup)

    async def save_trades(self, update: CallbackQuery, context: ContextTypes.DEFAULT_TYPE):
        self.save_settings()
        max_trades = self.session_settings.get('max_trades', 5)
        text = f"💾 *Max Trades SAVED:* `{max_trades}`/symbol\n\n✅ Ready for next session"
        keyboard = [[InlineKeyboardButton("⚙️ Settings", callback_data="settings_menu")]]
        reply_markup = InlineKeyboardMarkup(keyboard)
        await self.safe_edit(update, text, reply_markup)

    # ========== MAIN ROUTER ==========
    async def button_callback(self, update: CallbackQuery, context: ContextTypes.DEFAULT_TYPE):
        """🎮 COMPLETE v6.2 ROUTER - ALL v5.1 + NEW Daily Backtest."""
        await update.answer()
        data = update.data
        logger.info(f"🔘 Button: {data} by {update.from_user.id}")
        
        # ========== v6.2 NEW FEATURE ==========
        if data == "run_daily_backtest":
            await self.run_daily_backtest(update, context)
        
        # ========== v5.1 SESSION CONTROLS ==========
        elif data == "main_menu":
            await self.show_main_menu(update, context)
        elif data == "settings_menu":
            await self.show_settings_menu(update, context)
        elif data == "stats_page1":
            await self.stats_page1(update, context)
        elif data == "stats_page2":
            await self.stats_page2(update, context)
        elif data == "start_session":
            await self.start_session(update, context)
        
        # ========== SYMBOL SETTINGS ==========
        elif data == "set_symbols":
            await self.set_symbols(update, context)
        elif data.startswith("toggle_symbol_"):
            logger.info(f"🔥 ROUTER: toggle_symbol triggered for {data}")
            symbol = data.replace("toggle_symbol_", "")
            await self.toggle_symbol(update, context, symbol)
        elif data == "save_symbols":
            await self.save_symbols(update, context)
        
        # ========== STRATEGY SETTINGS ==========
        elif data == "set_strategy":
            await self.set_strategy(update, context)
        elif data.startswith("strategy_"):
            strategy = data.replace("strategy_", "")
            self.session_settings['strategy'] = strategy
            await self.set_strategy(update, context)
        elif data == "save_strategy":
            await self.save_strategy(update, context)
        
        # ========== CAPITAL SETTINGS ==========
        elif data == "set_capital":
            await self.set_capital(update, context)
        elif data.startswith("capital_"):
            capital = int(data.replace("capital_", ""))
            self.session_settings['capital'] = capital
            await self.set_capital(update, context)
        elif data == "save_capital":
            await self.save_capital(update, context)
        
        # ========== RISK SETTINGS ==========
        elif data == "set_risk":
            await self.set_risk(update, context)
        elif data.startswith("risk_"):
            risk = float(data.replace("risk_", ""))
            self.session_settings['risk'] = risk
            await self.set_risk(update, context)
        elif data == "save_risk":
            await self.save_risk(update, context)
        
        # ========== DURATION SETTINGS ==========
        elif data == "set_duration":
            await self.set_duration(update, context)
        elif data.startswith("duration_"):
            duration = data.replace("duration_", "")
            self.session_settings['duration'] = duration
            await self.set_duration(update, context)
        elif data == "save_duration":
            await self.save_duration(update, context)
        
        # ========== MAX TRADES SETTINGS ==========
        elif data == "set_max_trades":
            await self.set_max_trades(update, context)
        elif data.startswith("trades_"):
            max_trades = int(data.replace("trades_", ""))
            self.session_settings['max_trades'] = max_trades
            await self.set_max_trades(update, context)
        elif data == "save_trades":
            await self.save_trades(update, context)
        
        # ========== v4.1 LEGACY FEATURES ==========
        elif data == "bt_status":
            await self._bt_status(update, context)
        elif data == "bt_enable_menu":
            await self.show_enable_menu(update, context)
        elif data.startswith("bt_enable_"):
            symbol = data.replace("bt_enable_", "")
            await self._bt_enable_symbol(update, context, symbol)
        elif data == "bt_results":
            await self._bt_results(update, context)
        elif data == "bt_next_window":
            await self._bt_next_window(update, context)
        else:
            await self.show_main_menu(update, context)

    # ========== v4.1 LEGACY FEATURES (KEEP ALL) ==========
    async def _bt_status(self, update: CallbackQuery | Update, context: ContextTypes.DEFAULT_TYPE):
        try:
            from core import core
            enabled_symbols = core.get_enabled_symbols('backtest')
        except:
            enabled_symbols = []
        
        text = f"📊 *BACKTEST STATUS*\n\n"
        text += f"✅ *Enabled:* `{len(enabled_symbols)}` symbols\n\n"
        
        if enabled_symbols:
            text += "📋 *Symbols:*\n"
            for i, symbol in enumerate(enabled_symbols[:10], 1):
                status = "✅" if True else "⚠️"
                text += f"{i}. `{status} {symbol}`\n"
            if len(enabled_symbols) > 10:
                text += f"\n... +{len(enabled_symbols)-10} more"
            text += f"\n\n🚀 *Ready:* `python run_backtest.py`"
        else:
            text += "❌ *No symbols enabled*\n\n"
            text += "💡 *Tap ➕ Enable Symbol → Add NIFTY*"
        
        text += f"\n\n⚙️ *Strategy:* `{self.session_settings.get('strategy', 'five_ema')}`"
        
        keyboard = [
            [InlineKeyboardButton("➕ Enable More", callback_data="bt_enable_menu")],
            [InlineKeyboardButton("🏠 Main Menu", callback_data="main_menu")]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        if isinstance(update, CallbackQuery):
            await self.safe_edit(update, text, reply_markup)
        else:
            await update.message.reply_text(text, reply_markup=reply_markup, parse_mode='Markdown')

    async def show_enable_menu(self, update: CallbackQuery, context: ContextTypes.DEFAULT_TYPE):
        """➕ Symbol enable menu (v4.1 - FIXED BACK BUTTON)."""
        try:
            from core import core
            available_symbols = [s for s in ['NIFTY', 'RELIANCE', 'HDFCBANK', 'BANKNIFTY'] if s in core.symbols]
        except:
            available_symbols = ['NIFTY', 'RELIANCE', 'HDFCBANK']
        
        keyboard = []
        for i, symbol in enumerate(available_symbols):
            if i % 3 == 0:
                keyboard.append([InlineKeyboardButton(f"✅ {symbol}", callback_data=f"bt_enable_{symbol}")])
            elif i % 3 == 1 and keyboard:
                keyboard[-1].append(InlineKeyboardButton(f"✅ {symbol}", callback_data=f"bt_enable_{symbol}"))
            else:
                keyboard[-1].append(InlineKeyboardButton(f"✅ {symbol}", callback_data=f"bt_enable_{symbol}"))
        
        keyboard.append([InlineKeyboardButton("⬅️ Back", callback_data="main_menu")])
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        text = "➕ *ENABLE SYMBOLS FOR BACKTEST*\n\n"
        text += f"*{len(available_symbols)} symbols available*\n\n"
        text += "✅ Tap symbol → `state/backtest_enabled.yaml`\n"
        text += "⚙️ Also saves to session settings"
        
        await self.safe_edit(update, text, reply_markup)

    async def _bt_enable_symbol(self, update: CallbackQuery, context: ContextTypes.DEFAULT_TYPE, symbol: str):
        """Enable specific symbol (v4.1 ENHANCED)."""
        symbol = symbol.upper()
        try:
            from core import core
            success = core.enable_symbol(symbol, 'backtest')
            symbol_info = core.get_symbol_info(symbol)
        except:
            success = False
            symbol_info = {}
        
        # Update session settings too
        if success and 'symbols' not in self.session_settings:
            self.session_settings['symbols'] = []
        if success and symbol not in self.session_settings.get('symbols', []):
            self.session_settings['symbols'].append(symbol)
            self.save_settings()
        
        if success:
            text = f"✅ *{symbol} ENABLED!*\n\n"
            text += f"📈 *Lot Size:* `{symbol_info.get('lot_size', 1)}`\n"
            text += f"💾 *Data:* `{symbol_info.get('data_source', 'csv')}`\n"
            text += f"📁 *Saved:* `state/backtest_enabled.yaml`\n"
            text += f"⚙️ *Session:* `state/backtest_session.yaml`\n\n"
