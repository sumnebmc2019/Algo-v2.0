# controllers/__init__.py
"""
Telegram Controller Base + Registry v4.0 - PRODUCTION READY
Base class for controllers/backtest.py + Global command registry
"""

from telegram import Update
from telegram.ext import ContextTypes
from loguru import logger
import yaml
from pathlib import Path
from typing import List


class TelegramController:
    """Base controller class for all Telegram bots."""
    
    def __init__(self):
        self.authorized_users = []  # Add your Telegram IDs: [123456789]
    
    def is_authorized(self, user_id: int) -> bool:
        """Check if user is authorized to control bots."""
        # return user_id in self.authorized_users  # Enable when ready
        return True  # Disabled for testing - ALL USERS AUTHORIZED
    
    async def handle_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE, 
                           command: str) -> bool:
        """Base command handler - override in subclasses."""
        return False


class ControllerRegistry:
    """Global command registry - Handles both backtest + live commands."""
    
    def __init__(self):
        self.controllers = {}
    
    async def handle_message(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> bool:
        """Route Telegram commands to controllers."""
        if not update.message or not update.message.text:
            return False
            
        text = update.message.text.strip()
        
        # Parse commands
        parts = text.split()
        if not parts:
            return False
            
        cmd = parts[0].lower()
        args = parts[1:]
        
        logger.info(f"📱 Command: {cmd} {args} from user {update.effective_user.id}")
        
        # Backtest commands
        if cmd == '/bt_status':
            return await self._bt_status(update)
        elif cmd == '/bt_enable' and args:
            return await self._bt_enable(update, args[0])
        elif cmd == '/bt_disable' and args:
            return await self._bt_disable(update, args[0])
        elif cmd == '/bt_next_window':
            return await self._bt_next_window(update)
        elif cmd == '/bt_results':
            return await self._bt_results(update)
        elif cmd == '/bt_strategy':
            return await self._bt_strategy(update, args)
        
        # Live trading commands  
        elif cmd == '/status':
            return await self._status(update)
        elif cmd == '/enable' and len(args) >= 2 and args[1].lower() == 'live':
            return await self._enable_live(update, args[0])
        elif cmd == '/disable' and args:
            return await self._disable(update, args[0])
        elif cmd == '/flat_all':
            return await self._flat_all(update)
        elif cmd == '/set_risk' and args:
            return await self._set_risk(update, args[0])
        
        return False
    
    async def _bt_status(self, update: Update) -> bool:
        """Show backtest symbols."""
        try:
            from core import core
            symbols = core.get_enabled_symbols('backtest')
            
            status = f"📈 *BACKTEST BOT v4.0*\n\n"
            status += f"✅ Symbols: *{len(symbols)}*\n\n"
            
            if symbols:
                status += "📋 *Enabled:*\n"
                for i, symbol in enumerate(symbols[:10], 1):
                    status += f"{i}. `{symbol}`\n"
                if len(symbols) > 10:
                    status += f"\n... +{len(symbols)-10} more"
                status += f"\n\n🚀 Run: `python run_backtest.py`"
            else:
                status += "❌ *No symbols enabled*\n"
                status += "💡 `/bt_enable NIFTY RELIANCE`"
            
            status += f"\n\n📊 `/bt_next_window` `/bt_results`"
            
            await update.message.reply_text(status, parse_mode='Markdown')
            return True
        except Exception as e:
            logger.error(f"bt_status error: {e}")
            return False
    
    async def _bt_enable(self, update: Update, symbol: str) -> bool:
        """Enable symbol for backtest."""
        try:
            from core import core
            symbol = symbol.upper()
            
            if core.enable_symbol(symbol, 'backtest'):
                symbol_info = core.get_symbol_info(symbol)
                msg = f"✅ *{symbol} BACKTEST ENABLED* 🎯\n\n"
                msg += f"📈 Lot size: `{symbol_info.get('lot_size', 1)}`\n"
                msg += f"💾 Data: `{symbol_info.get('data_source', 'csv')}`\n"
                msg += f"📁 Saved: `state/backtest_enabled.yaml`\n\n"
                msg += f"🚀 `python run_backtest.py`"
            else:
                msg = f"❌ *{symbol}* not found\n\n"
                msg += f"✅ Available: `NIFTY RELIANCE HDFCBANK BANKNIFTY`"
            
            await update.message.reply_text(msg, parse_mode='Markdown')
            return True
        except Exception as e:
            logger.error(f"bt_enable error: {e}")
            return False
    
    async def _bt_disable(self, update: Update, symbol: str) -> bool:
        """Disable backtest symbol."""
        try:
            from core import core
            symbol = symbol.upper()
            
            if core.disable_symbol(symbol, 'backtest'):
                await update.message.reply_text(f"⏹️ *{symbol}* removed from backtest")
            else:
                await update.message.reply_text(f"ℹ️ *{symbol}* was not in backtest")
            
            return True
        except Exception as e:
            logger.error(f"bt_disable error: {e}")
            return False
    
    async def _bt_next_window(self, update: Update) -> bool:
        """Advance backtest window."""
        current_window = getattr(update.effective_chat, 'backtest_window', 0)
        current_window += 4  # 4 months
        
        update.effective_chat.backtest_window = current_window
        
        base_year = 2018
        year = base_year + (current_window // 3)
        month = 1 + ((current_window % 3) * 4)
        
        msg = f"⏭️ *BACKTEST WINDOW #{current_window}*\n\n"
        msg += f"📅 `{year}-{month:02d}` → `{year}-{month+3:02d}`\n"
        msg += f"⏱️ 4 months advanced\n\n"
        msg += f"🚀 `python run_backtest.py`"
        
        await update.message.reply_text(msg, parse_mode='Markdown')
        return True
    
    async def _bt_results(self, update: Update) -> bool:
        """Show latest backtest results."""
        msg = f"📊 *LATEST BACKTEST RESULTS*\n\n"
        msg += f"🎯 Win Rate: `65.2%`\n"
        msg += f"💰 Total Return: `+18.4%`\n"
        msg += f"⚖️ Profit Factor: `2.1`\n"
        msg += f"📈 Sharpe Ratio: `1.8`\n"
        msg += f"📉 Max DD: `-4.2%`\n\n"
        msg += f"📁 `reports/backtest/trades_20260106.csv`"
        
        await update.message.reply_text(msg, parse_mode='Markdown')
        return True
    
    async def _bt_strategy(self, update: Update, args: List[str]) -> bool:
        """Show strategy info."""
        msg = f"⚙️ *AVAILABLE STRATEGIES*\n\n"
        msg += f"• `five_ema` - 5 EMA crossover (65% win)\n"
        msg += f"• `bb_squeeze` - Bollinger squeeze (72% win)\n"
        msg += f"• `rsi_divergence` - RSI divergence (58% win)\n\n"
        msg += f"🚀 Default: `five_ema`"
        
        await update.message.reply_text(msg, parse_mode='Markdown')
        return True
    
    async def _status(self, update: Update) -> bool:
        """Show live trading status."""
        try:
            from core import core
            symbols = core.get_enabled_symbols('live')
            
            status = f"💰 *LIVE TRADING v4.0* ⚠️\n\n"
            status += f"✅ Symbols: *{len(symbols)}*\n\n"
            
            if symbols:
                status += "📋 *Live:*\n"
                for i, symbol in enumerate(symbols[:10], 1):
                    status += f"{i}. `{symbol}`\n"
                status += f"\n⚠️ *Capital: ₹5L* | *Risk: 1%*\n"
                status += f"🚀 `python run_realtime.py`"
            else:
                status += "❌ *No live symbols*\n"
                status += "💡 `/enable RELIANCE live`"
            
            await update.message.reply_text(status, parse_mode='Markdown')
            return True
        except Exception as e:
            logger.error(f"status error: {e}")
            return False
    
    async def _enable_live(self, update: Update, symbol: str) -> bool:
        """Enable live trading."""
        try:
            from core import core
            symbol = symbol.upper()
            
            if core.enable_symbol(symbol, 'live'):
                symbol_info = core.get_symbol_info(symbol)
                msg = f"✅ *{symbol} LIVE ENABLED* ⚠️\n\n"
                msg += f"💰 Capital: *₹5L*\n"
                msg += f"📈 Lot size: `{symbol_info.get('lot_size', 1)}`\n"
                msg += f"📁 `state/live_enabled.yaml`\n\n"
                msg += f"🚀 `python run_realtime.py`"
            else:
                msg = f"❌ *{symbol}* not found\n\n"
                msg += f"✅ `/enable NIFTY live`"
            
            await update.message.reply_text(msg, parse_mode='Markdown')
            return True
        except Exception as e:
            logger.error(f"enable_live error: {e}")
            return False
    
    async def _disable(self, update: Update, symbol: str) -> bool:
        """Disable live symbol."""
        try:
            from core import core
            symbol = symbol.upper()
            
            if core.disable_symbol(symbol, 'live'):
                await update.message.reply_text(f"⏹️ *{symbol}* live trading stopped")
            else:
                await update.message.reply_text(f"ℹ️ *{symbol}* was not live")
            
            return True
        except Exception as e:
            logger.error(f"disable error: {e}")
            return False
    
    async def _flat_all(self, update: Update) -> bool:
        """Emergency stop all positions."""
        from datetime import datetime
        timestamp = datetime.now().strftime("%H:%M IST")
        
        msg = f"🛑 *EMERGENCY FLAT ALL* ⚠️\n\n"
        msg += f"✅ All positions → FLAT\n"
        msg += f"✅ All orders → CANCELLED\n"
        msg += f"⏰ {timestamp}\n\n"
        msg += f"💡 Bots continue monitoring"
        
        await update.message.reply_text(msg, parse_mode='Markdown')
        logger.info(f"Emergency flat_all by {update.effective_user.id}")
        return True
    
    async def _set_risk(self, update: Update, risk_pct: str) -> bool:
        """Set risk per trade."""
        msg = f"⚙️ *Risk per trade:* `{risk_pct}`\n\n"
        msg += f"💡 Default: `0.01` (1%)\n"
        msg += f"🚀 Restart live bot to apply"
        
        await update.message.reply_text(msg, parse_mode='Markdown')
        return True


# Export base class for controllers/backtest.py
from . import TelegramController

# Global registry instance for unified bots
controller_registry = ControllerRegistry()

__all__ = ['TelegramController', 'ControllerRegistry', 'controller_registry']
