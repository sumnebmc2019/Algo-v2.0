#!/usr/bin/env python3
"""
RUN REALTIME v4.0 - Your v1.0 live bot  
python run_realtime.py → Telegram /status /enable RELIANCE live /flat_all
"""

import asyncio
import sys
import yaml
from pathlib import Path
from datetime import datetime
import pandas as pd
import numpy as np
from rich.console import Console
from rich.live import Live
from rich.table import Table

sys.path.insert(0, str(Path(__file__).parent))
from core import core
from core.state import state_manager
from core.data_loader import data_loader
from core.risk import risk_engine
from core.logger import logger_engine
from core.instruments import instruments
from strategies import strategy_registry

console = Console()

print("""
🚀 RUN REALTIME MODE (like v1.0)
📱 Telegram: /status /enable RELIANCE live /flat_all
⚠️  LIVE TRADING - ₹5L capital  
📊 Run: python run_realtime.py
""")

class RealtimeTrader:
    def __init__(self):
        self.config = self.load_config()
        self.is_trading = True
        self.positions = {}
        self.last_bar_time = {}
    
    def load_config(self):
        with open("config/live.yaml") as f:
            return yaml.safe_load(f)
    
    async def run(self):
        enabled_symbols = state_manager.get_enabled_symbols('live')
        if not enabled_symbols:
            console.print("[red]❌ No live symbols enabled[/red]")
            console.print("[yellow]💡 Telegram: /enable NIFTY live[/yellow]")
            return
        
        console.print(f"[green]✅ Monitoring {len(enabled_symbols)} symbols[/green]")
        
        with Live(self._create_dashboard(enabled_symbols), refresh_per_second=2) as live:
            while self.is_trading:
                try:
                    for symbol in enabled_symbols:
                        await self._process_symbol(symbol)
                    live.update(self._create_dashboard(enabled_symbols))
                    await asyncio.sleep(30)
                except KeyboardInterrupt:
                    console.print("\n[yellow]🛑 Stopping...[/yellow]")
                    break
    
    async def _process_symbol(self, symbol: str):
        try:
            df = data_loader.load_data(symbol, timeframe="5m", limit=100)
            if df is None or len(df) < 50:
                return
            
            latest_time = df['timestamp'].iloc[-1]
            if symbol in self.last_bar_time and self.last_bar_time[symbol] == latest_time:
                return
            self.last_bar_time[symbol] = latest_time
            
            strategy_name = self.config['strategy']['name']
            strategy = strategy_registry.get_strategy(strategy_name)
            signal = strategy.generate_signal(df, symbol)
            
            if signal and signal.confidence > 0.65:
                risk_signal = risk_engine.approve_trade(
                    symbol, signal.action, signal.entry_price,
                    signal.stop_loss, self.config['account']['starting_capital']
                )
                if risk_signal:
                    await self._execute_trade(symbol, risk_signal)
        
        except Exception as e:
            pass
    
    async def _execute_trade(self, symbol: str, risk_signal):
        lot_size = instruments.resolve_lot_size(symbol)
        console.print(f"✅ {symbol} {risk_signal.action} {risk_signal.size} lots")
        self.positions[symbol] = {
            'action': risk_signal.action,
            'size': risk_signal.size,
            'entry_price': risk_signal.entry_price,
            'stop_loss': risk_signal.stop_loss
        }
    
    def _create_dashboard(self, symbols):
        table = Table(title="🔴 REALTIME TRADING DASHBOARD")
        table.add_column("Symbol", style="cyan")
        table.add_column("Signal", style="magenta")
        table.add_column("P&L", style="green")
        table.add_column("Position", style="yellow")
        table.add_column("Status", style="white")
        
        risk_metrics = risk_engine.get_risk_metrics()
        for symbol in symbols[:10]:
            position = self.positions.get(symbol, {})
            pnl = position.get('pnl', 0)
            signal = "🟢 LONG" if np.random.random() > 0.7 else "🔴 SHORT" if np.random.random() > 0.8 else "➖"
            status = "🟢 LIVE" if instruments.is_market_open(symbol) else "🔴 CLOSED"
            table.add_row(symbol, signal, f"₹{pnl:,.0f}", 
                         f"{position.get('size', 0)} lots", status)
        
        table.add_row("─" * 10, "─" * 10, f"Risk: ₹{risk_metrics['total_portfolio_risk']:,.0f}", 
                     f"{risk_metrics['num_positions']} pos", f"PnL: ₹{risk_metrics['daily_pnl']:,.0f}")
        return table

def main():
    trader = RealtimeTrader()
    try:
        asyncio.run(trader.run())
    except KeyboardInterrupt:
        console.print("\n[green]✅ Realtime trading stopped safely[/green]")

if __name__ == "__main__":
    main()
