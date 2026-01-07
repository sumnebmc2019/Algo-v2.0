# core/__init__.py
"""
Universal Algo Trading Core v4.0 - Multi-Asset Orchestrator
NSE → Forex → Crypto → Commodities | Backtest → Paper → Live
Telegram Controlled | Pluggable Architecture
"""

import os
import yaml
import logging
from pathlib import Path
from typing import Dict, List, Any, Optional
from datetime import datetime
import pandas as pd
from loguru import logger

# Ensure directories exist
for dir_path in ["data", "reports", "state", "logs", "strategies", "controllers"]:
    Path(dir_path).mkdir(exist_ok=True)

# Configure logging
logger.add("logs/algo_{time:YYYY-MM-DD}.log", rotation="1 day", level="INFO", 
           format="{time:YYYY-MM-DD HH:mm:ss} | {level} | {name}:{function}:{line} - {message}")


class UniversalCore:
    """Master orchestrator for all trading modes."""
    
    def __init__(self, root_dir: str = "."):
        self.root_dir = Path(root_dir)
        self.config_dir = self.root_dir / "config"
        self.state_dir = self.root_dir / "state"
        self.data_dir = self.root_dir / "data"
        self.report_dir = self.root_dir / "reports"
        
        # ✅ Private attributes (no @property conflict)
        self._data_loader = None
        self._risk_engine = None
        self._instruments = None
        
        # Load configurations
        self.symbols = self._load_symbols()
        self.modes = ["backtest", "paper", "live"]
        self.state = self._load_state()
        
        # ✅ Create config/symbols.yaml if missing
        self._ensure_default_config()
        
        logger.info("🚀 UniversalCore initialized - Multi-asset ready")
    
    def _ensure_default_config(self):
        """Create default config/symbols.yaml if missing."""
        symbols_file = self.config_dir / "symbols.yaml"
        if not symbols_file.exists():
            self.config_dir.mkdir(exist_ok=True)
            default_symbols = {
                'markets': {
                    'NSE': {
                        'description': 'National Stock Exchange',
                        'symbols': {
                            'NIFTY': {
                                'lot_size': 50,
                                'tick_size': 0.05,
                                'base_price': 24000,
                                'data_source': 'csv',
                                'market': 'NSE'
                            },
                            'RELIANCE': {
                                'lot_size': 250,
                                'tick_size': 0.5,
                                'base_price': 2900,
                                'data_source': 'csv',
                                'market': 'NSE'
                            },
                            'HDFCBANK': {
                                'lot_size': 500,
                                'tick_size': 0.5,
                                'base_price': 1650,
                                'data_source': 'csv',
                                'market': 'NSE'
                            }
                        }
                    }
                }
            }
            with open(symbols_file, "w", encoding='utf-8') as f:
                yaml.dump(default_symbols, f, default_flow_style=False, allow_unicode=True)
            logger.info(f"✅ Created default symbols.yaml: {symbols_file}")
    
    def _load_symbols(self) -> Dict[str, Any]:
        """Load universal symbol master list."""
        symbols_file = self.config_dir / "symbols.yaml"
        if not symbols_file.exists():
            logger.warning(f"⚠️ symbols.yaml missing, using defaults")
            return self._get_default_symbols()
        
        try:
            with open(symbols_file, "r", encoding='utf-8') as f:
                symbols_data = yaml.safe_load(f) or {}
        except Exception as e:
            logger.error(f"❌ Error loading symbols.yaml: {e}")
            return self._get_default_symbols()
        
        # Flatten nested structure for quick access
        flat_symbols = {}
        markets_data = symbols_data.get("markets", {})
        for market, market_data in markets_data.items():
            for symbol_name, symbol_data in market_data.get("symbols", {}).items():
                symbol_data["market"] = market
                flat_symbols[symbol_name.upper()] = symbol_data
        
        logger.info(f"✅ Loaded {len(flat_symbols)} symbols from {len(markets_data)} markets")
        return flat_symbols
    
    def _get_default_symbols(self) -> Dict[str, Any]:
        """Default symbols when config missing."""
        return {
            'NIFTY': {
                'lot_size': 50,
                'tick_size': 0.05,
                'base_price': 24000,
                'data_source': 'csv',
                'market': 'NSE'
            }
        }
    
    def _load_state(self) -> Dict[str, List[str]]:
        """Load Telegram symbol selections."""
        state = {}
        for mode in self.modes:
            state[mode] = self._load_mode_state(mode)
        return state
    
    def _load_mode_state(self, mode: str) -> List[str]:
        """Load enabled symbols for specific mode."""
        state_file = self.state_dir / f"{mode}_enabled.yaml"
        if state_file.exists():
            try:
                with open(state_file, "r", encoding='utf-8') as f:
                    symbols = yaml.safe_load(f)
                    return symbols if isinstance(symbols, list) else []
            except Exception as e:
                logger.error(f"Error loading {state_file}: {e}")
                return []
        return []
    
    def save_state(self):
        """Persist Telegram symbol selections."""
        self.state_dir.mkdir(exist_ok=True)
        for mode in self.modes:
            state_file = self.state_dir / f"{mode}_enabled.yaml"
            try:
                with open(state_file, "w", encoding='utf-8') as f:
                    yaml.dump(self.state[mode], f, default_flow_style=False)
            except Exception as e:
                logger.error(f"Error saving {state_file}: {e}")
        logger.info("✅ State persisted")
    
    def enable_symbol(self, symbol: str, mode: str) -> bool:
        """Telegram: /enable RELIANCE live"""
        symbol = symbol.upper()
        if symbol not in self.symbols:
            logger.warning(f"❌ Symbol {symbol} not found in config")
            return False
        
        if symbol not in self.state.get(mode, []):
            self.state.setdefault(mode, []).append(symbol)
            self.save_state()
            logger.info(f"✅ {symbol} enabled for {mode}")
            return True
        logger.info(f"ℹ️ {symbol} already enabled for {mode}")
        return False
    
    def disable_symbol(self, symbol: str, mode: str) -> bool:
        """Telegram: /disable RELIANCE backtest"""
        symbol = symbol.upper()
        if mode in self.state and symbol in self.state[mode]:
            self.state[mode].remove(symbol)
            self.save_state()
            logger.info(f"⏹️ {symbol} disabled for {mode}")
            return True
        return False
    
    def get_enabled_symbols(self, mode: str) -> List[str]:
        """Get currently enabled symbols for mode."""
        return self.state.get(mode, [])
    
    def get_symbol_info(self, symbol: str) -> Dict[str, Any]:
        """Get complete symbol configuration."""
        return self.symbols.get(symbol.upper(), {})
    
    def get_markets(self) -> List[str]:
        """Get all supported markets."""
        markets = set()
        for symbol_data in self.symbols.values():
            markets.add(symbol_data.get('market', 'UNKNOWN'))
        return list(markets)
    
    def load_mode_config(self, mode: str) -> Dict:
        """Load configuration for specific mode."""
        config_file = self.config_dir / f"{mode}.yaml"
        if config_file.exists():
            try:
                with open(config_file, "r", encoding='utf-8') as f:
                    return yaml.safe_load(f) or {}
            except Exception as e:
                logger.error(f"Error loading {config_file}: {e}")
        return {}
    
    # Lazy loading properties
    @property
    def data_engine(self):
        if self._data_loader is None:
            try:
                from .data_loader import DataLoader
                self._data_loader = DataLoader(self.data_dir)
            except ImportError:
                logger.warning("DataLoader not available")
                self._data_loader = None
        return self._data_loader
    
    @property
    def risk_engine(self):
        if self._risk_engine is None:
            try:
                from .risk import RiskEngine
                self._risk_engine = RiskEngine()
            except ImportError:
                logger.warning("RiskEngine not available")
                self._risk_engine = None
        return self._risk_engine
    
    @property
    def instruments(self):
        if self._instruments is None:
            try:
                from .instruments import Instruments
                self._instruments = Instruments(self.symbols)
            except ImportError:
                logger.warning("Instruments not available")
                self._instruments = None
        return self._instruments


# Global core instance
core = UniversalCore()


# Quick API for Telegram controllers (Your controllers/backtest.py uses these)
def enable_symbol(symbol: str, mode: str) -> bool:
    """Quick API for controllers."""
    return core.enable_symbol(symbol, mode)


def disable_symbol(symbol: str, mode: str) -> bool:
    """Quick API for controllers."""
    return core.disable_symbol(symbol, mode)


def get_enabled_symbols(mode: str) -> List[str]:
    """Quick API for controllers."""
    return core.get_enabled_symbols(mode)


def get_symbol_info(symbol: str) -> Dict[str, Any]:
    """Quick API for controllers."""
    return core.get_symbol_info(symbol)


# Export everything
__all__ = [
    'core', 'enable_symbol', 'disable_symbol', 'get_enabled_symbols', 'get_symbol_info',
    'UniversalCore'
]

# Compatibility exports (package-level). Some modules import `from core import state_manager`.
try:
    from .state_manager import state_manager as state_manager
    from .risk import risk_engine as risk_engine
    from .instruments import instruments as instruments
    from .data_loader import data_loader as data_loader
    from .logger import logger_engine as logger_engine
except Exception:
    # If something goes wrong during import (partial init), expose None placeholders.
    state_manager = None
    risk_engine = None
    instruments = None
    data_loader = None
    logger_engine = None

# Extend exports
__all__.extend(['state_manager', 'risk_engine', 'instruments', 'data_loader', 'logger_engine'])
