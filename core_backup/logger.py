# core/logger.py
"""
Structured Logging Engine v4.0 - Production Ready
CSV Trades + JSON P&L + HTML Reports + Telegram Alerts
Multi-format: Terminal → File → Database ready
"""

import pandas as pd
import json
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Any, Optional
from dataclasses import dataclass
from loguru import logger
import yaml

@dataclass
class TradeLog:
    """Structured trade record."""
    timestamp: datetime
    symbol: str
    action: str           # LONG/SHORT/FLAT
    entry_price: float
    exit_price: float
    size: float           # Lots/shares
    pnl_pct: float
    pnl_abs: float
    duration_min: float
    strategy: str
    mode: str             # backtest/paper/live
    risk_pct: float

class Logger:
    """Universal structured logging for all trading modes."""
    
    def __init__(self, log_dir: str = "logs"):
        self.log_dir = Path(log_dir)
        self.log_dir.mkdir(exist_ok=True)
        self.trades: List[TradeLog] = []
        self.daily_pnl = {}
        
        # Daily trade files
        self._setup_daily_files()
    
    def _setup_daily_files(self):
        """Setup daily CSV/JSON files."""
        date_str = datetime.now().strftime("%Y%m%d")
        
        self.trades_file = self.log_dir / f"trades_{date_str}.csv"
        self.pnl_file = self.log_dir / f"pnl_{date_str}.json"
        self.metrics_file = self.log_dir / f"metrics_{date_str}.yaml"
    
    def log_trade(self, trade: TradeLog):
        """Log completed trade."""
        self.trades.append(trade)
        
        # Append to CSV
        trade_dict = {
            'timestamp': trade.timestamp.isoformat(),
            'symbol': trade.symbol,
            'action': trade.action,
            'entry_price': trade.entry_price,
            'exit_price': trade.exit_price,
            'size': trade.size,
            'pnl_pct': trade.pnl_pct,
            'pnl_abs': trade.pnl_abs,
            'duration_min': trade.duration_min,
            'strategy': trade.strategy,
            'mode': trade.mode,
            'risk_pct': trade.risk_pct
        }
        
        # Append to CSV (create if not exists)
        df_new = pd.DataFrame([trade_dict])
        if self.trades_file.exists():
            df_existing = pd.read_csv(self.trades_file)
            df_combined = pd.concat([df_existing, df_new], ignore_index=True)
        else:
            df_combined = df_new
        
        df_combined.to_csv(self.trades_file, index=False)
        
        # Update daily P&L
        symbol = trade.symbol
        date = trade.timestamp.date()
        if date not in self.daily_pnl:
            self.daily_pnl[date] = {}
        
        self.daily_pnl[date][symbol] = self.daily_pnl[date].get(symbol, 0) + trade.pnl_abs
        
        logger.info(f"💰 TRADE: {trade.symbol} {trade.action} PnL: ₹{trade.pnl_abs:,.0f} ({trade.pnl_pct:.1f}%)")
    
    def log_position_update(self, symbol: str, action: str, size: float, price: float):
        """Log position open/update."""
        logger.info(f"📈 POSITION: {symbol} {action} {size} @ ₹{price:,.0f}")
        
        # Hourly position snapshot
        snapshot_file = self.log_dir / f"positions_{datetime.now().strftime('%Y%m%d_%H')}.csv"
        snapshot = {
            'timestamp': datetime.now().isoformat(),
            'symbol': symbol,
            'action': action,
            'size': size,
            'price': price
        }
        
        df_new = pd.DataFrame([snapshot])
        if snapshot_file.exists():
            df_existing = pd.read_csv(snapshot_file)
            df_combined = pd.concat([df_existing, df_new], ignore_index=True)
        else:
            df_combined = df_new
        
        df_combined.to_csv(snapshot_file, index=False)
    
    def log_signal(self, symbol: str, action: str, confidence: float, price: float):
        """Log strategy signal (for analysis)."""
        signal_file = self.log_dir / f"signals_{datetime.now().strftime('%Y%m%d')}.csv"
        signal_data = {
            'timestamp': datetime.now().isoformat(),
            'symbol': symbol,
            'action': action,
            'confidence': confidence,
            'price': price
        }
        
        df_new = pd.DataFrame([signal_data])
        if signal_file.exists():
            df_existing = pd.read_csv(signal_file)
            df_combined = pd.concat([df_existing, df_new], ignore_index=True)
        else:
            df_combined = df_new
        
        df_combined.to_csv(signal_file, index=False)
    
    def save_metrics(self, metrics: Dict):
        """Save performance metrics."""
        metrics['timestamp'] = datetime.now().isoformat()
        metrics['total_trades'] = len(self.trades)
        
        # Calculate additional metrics
        df_trades = pd.DataFrame([t.__dict__ for t in self.trades])
        if not df_trades.empty:
            metrics.update({
                'win_rate': (df_trades['pnl_pct'] > 0).mean() * 100,
                'total_pnl': df_trades['pnl_abs'].sum(),
                'avg_win': df_trades[df_trades['pnl_pct'] > 0]['pnl_pct'].mean(),
                'avg_loss': df_trades[df_trades['pnl_pct'] < 0]['pnl_pct'].mean()
            })
        
        # Save YAML metrics
        with open(self.metrics_file, 'w') as f:
            yaml.dump(metrics, f, default_flow_style=False)
    
    def get_daily_summary(self) -> Dict:
        """Get today's P&L summary."""
        today = datetime.now().date()
        today_pnl = self.daily_pnl.get(today, {})
        
        return {
            'date': str(today),
            'total_pnl': sum(today_pnl.values()),
            'trades_today': len(self.trades),
            'symbols_traded': len(today_pnl),
            'by_symbol': {k: f"₹{v:,.0f}" for k, v in today_pnl.items()}
        }
    
    def generate_html_report(self):
        """Generate HTML performance dashboard."""
        date_str = datetime.now().strftime("%Y%m%d")
        html_file = self.log_dir / f"report_{date_str}.html"
        
        # Simple HTML (production would use plotly/jinja2)
        html_content = f"""
        <html>
        <head><title>Algo Trading Report - {date_str}</title></head>
        <body>
            <h1>🚀 Trading Report {date_str}</h1>
            <h2>Today's P&L: ₹{self.get_daily_summary()['total_pnl']:,.0f}</h2>
            <p>Trades: {len(self.trades)} | Win Rate: {self.get_win_rate():.1f}%</p>
        </body>
        </html>
        """
        
        with open(html_file, 'w') as f:
            f.write(html_content)
    
    def get_win_rate(self) -> float:
        """Calculate win rate from logged trades."""
        if not self.trades:
            return 0.0
        return sum(1 for t in self.trades if t.pnl_pct > 0) / len(self.trades) * 100

# Global logger instance
logger_engine = Logger()
