# core/state.py
"""
Universal State Engine v4.0 - Production Persistence
Telegram selections + Session recovery + Config override
Survives restarts → Zero data loss → Production ready
"""

import yaml
import json
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Any, Optional
from dataclasses import dataclass
from loguru import logger

from . import core

@dataclass
class TradingState:
    """Complete trading session state."""
    timestamp: datetime
    mode: str                 # backtest/paper/live
    enabled_symbols: List[str]
    current_positions: Dict[str, Any]
    strategy_params: Dict[str, Any]
    risk_params: Dict[str, Any]
    daily_pnl: float
    total_trades: int
    circuit_breakers: Dict[str, bool]

class StateManager:
    """Universal state persistence across all components."""
    
    def __init__(self, state_dir: str = "state"):
        self.state_dir = Path(state_dir)
        self.state_dir.mkdir(exist_ok=True)
        
        # Mode-specific symbol states (Telegram controlled)
        self.symbol_states = self._load_symbol_states()
        
        # Global trading state
        self.global_state = self._load_global_state()
        
        # Strategy states
        self.strategy_states = self._load_strategy_states()
    
    def _load_symbol_states(self) -> Dict[str, List[str]]:
        """Load Telegram symbol selections."""
        states = {}
        for mode in ['backtest', 'paper', 'live']:
            state_file = self.state_dir / f"{mode}_enabled.yaml"
            if state_file.exists():
                with open(state_file, 'r') as f:
                    states[mode] = yaml.safe_load(f) or []
            else:
                # Default symbols from config
                states[mode] = core.symbols.get('defaults', {}).get(mode, [])
        
        return states
    
    def _load_global_state(self) -> Dict:
        """Load global trading state (positions, P&L)."""
        state_file = self.state_dir / "global_state.yaml"
        if state_file.exists():
            with open(state_file, 'r') as f:
                return yaml.safe_load(f) or {}
        return {
            'last_run': None,
            'total_capital': 100000,
            'daily_pnl': 0.0,
            'positions': {},
            'circuit_breakers': {}
        }
    
    def _load_strategy_states(self) -> Dict:
        """Load strategy-specific states."""
        state_file = self.state_dir / "strategy_states.json"
        if state_file.exists():
            with open(state_file, 'r') as f:
                return json.load(f)
        return {}
    
    def save_symbol_state(self, mode: str, symbols: List[str]):
        """Save Telegram symbol selection."""
        state_file = self.state_dir / f"{mode}_enabled.yaml"
        with open(state_file, 'w') as f:
            yaml.dump(symbols, f)
        logger.info(f"✅ Saved {len(symbols)} symbols for {mode}")
    
    def enable_symbol(self, symbol: str, mode: str) -> bool:
        """Telegram: /enable RELIANCE live"""
        symbol = symbol.upper()
        if symbol not in core.symbols:
            return False
        
        if symbol not in self.symbol_states[mode]:
            self.symbol_states[mode].append(symbol)
            self.save_symbol_state(mode, self.symbol_states[mode])
            return True
        return False
    
    def disable_symbol(self, symbol: str, mode: str) -> bool:
        """Telegram: /disable NIFTY backtest"""
        symbol = symbol.upper()
        if symbol in self.symbol_states[mode]:
            self.symbol_states[mode].remove(symbol)
            self.save_symbol_state(mode, self.symbol_states[mode])
            return True
        return False
    
    def get_enabled_symbols(self, mode: str) -> List[str]:
        """Get enabled symbols for mode."""
        return self.symbol_states.get(mode, [])
    
    def save_global_state(self, state: Dict):
        """Save global trading state."""
        state['last_updated'] = datetime.now().isoformat()
        state_file = self.state_dir / "global_state.yaml"
        with open(state_file, 'w') as f:
            yaml.dump(state, f)
    
    def update_position(self, symbol: str, position: Dict):
        """Update live position state."""
        self.global_state['positions'][symbol] = {
            'timestamp': datetime.now().isoformat(),
            'size': position.get('size'),
            'entry_price': position.get('entry_price'),
            'pnl': position.get('pnl', 0)
        }
        self.save_global_state(self.global_state)
    
    def save_trading_state(self, trading_state: TradingState):
        """Save complete trading session state."""
        state_data = {
            'timestamp': trading_state.timestamp.isoformat(),
            'mode': trading_state.mode,
            'enabled_symbols': trading_state.enabled_symbols,
            'current_positions': trading_state.current_positions,
            'strategy_params': trading_state.strategy_params,
            'risk_params': trading_state.risk_params,
            'daily_pnl': trading_state.daily_pnl,
            'total_trades': trading_state.total_trades,
            'circuit_breakers': trading_state.circuit_breakers
        }
        
        state_file = self.state_dir / f"trading_state_{trading_state.mode}.yaml"
        with open(state_file, 'w') as f:
            yaml.dump(state_data, f)
    
    def load_trading_state(self, mode: str) -> Optional[TradingState]:
        """Load previous trading state."""
        state_file = self.state_dir / f"trading_state_{mode}.yaml"
        if state_file.exists():
            with open(state_file, 'r') as f:
                state_data = yaml.safe_load(f)
            
            return TradingState(
                timestamp=datetime.fromisoformat(state_data['timestamp']),
                mode=state_data['mode'],
                enabled_symbols=state_data['enabled_symbols'],
                current_positions=state_data['current_positions'],
                strategy_params=state_data['strategy_params'],
                risk_params=state_data['risk_params'],
                daily_pnl=state_data['daily_pnl'],
                total_trades=state_data['total_trades'],
                circuit_breakers=state_data['circuit_breakers']
            )
        return None
    
    def reset_daily_state(self):
        """Reset daily P&L and counters."""
        self.global_state['daily_pnl'] = 0.0
        self.global_state['trades_today'] = 0
        self.save_global_state(self.global_state)
    
    def get_status_summary(self) -> Dict:
        """Get complete system status."""
        return {
            'timestamp': datetime.now().isoformat(),
            'backtest_symbols': len(self.symbol_states['backtest']),
            'paper_symbols': len(self.symbol_states['paper']),
            'live_symbols': len(self.symbol_states['live']),
            'positions': len(self.global_state.get('positions', {})),
            'daily_pnl': self.global_state.get('daily_pnl', 0),
            'circuit_breakers': self.global_state.get('circuit_breakers', {})
        }

# Global state manager instance
state_manager = StateManager()
