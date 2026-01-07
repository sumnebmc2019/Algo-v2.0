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

# Ensure directories exist
for dir_path in ["data", "reports", "state", "logs", "strategies", "controllers"]:
    Path(dir_path).mkdir(exist_ok=True)

# Configure logging
from loguru import logger
logger.add("logs/algo_{time:YYYY-MM-DD}.log", rotation="1 day", level="INFO")

class UniversalCore:
    """Master orchestrator for all trading modes."""
    
    def __init__(self, root_dir: str = "."):
        self.root_dir = Path(root_dir)
        self.config_dir = self.root_dir / "config"
        self.state_dir = self.root_dir / "state"
        self.data_dir = self.root_dir / "data"
        
        # Load configurations
        self.symbols = self._load_symbols()
        self.modes = ["backtest", "paper", "live"]
        self.state = self._load_state()
        
        # Core engines (lazy loaded)
        self.data_loader = None
        self.risk_engine = None
        self.instruments = None
        
        logger.info("🚀 UniversalCore initialized - Multi-asset ready")
    
    def _load_symbols(self) -> Dict[str, Any]:
        """Load universal symbol master list."""
        with open(self.config_dir / "symbols.yaml", "r") as f:
            symbols = yaml.safe_load(f)
        
        # Flatten for quick access
        flat_symbols = {}
        for market, market_data in symbols["markets"].items():
            for symbol_name, symbol_data in market_data["symbols"].items():
                symbol_data["market"] = market
                flat_symbols[symbol_name] = symbol_data
        
        logger.info(f"✅ Loaded {len(flat_symbols)} symbols from {len(symbols['markets'])} markets")
        return flat_symbols
    
    def _load_state(self) -> Dict[str, List[str]]:
        """Load Telegram symbol selections."""
        state = {
            "backtest": self._load_mode_state("backtest"),
            "paper": self._load_mode_state("paper"), 
            "live": self._load_mode_state("live")
        }
        return state
    
    def _load_mode_state(self, mode: str) -> List[str]:
        """Load enabled symbols for specific mode."""
        state_file = self.state_dir / f"{mode}_enabled.yaml"
        if state_file.exists():
            with open(state_file, "r") as f:
                return yaml.safe_load(f) or []
        return []
    
    def save_state(self):
        """Persist Telegram symbol selections."""
        for mode in self.modes:
            state_file = self.state_dir / f"{mode}_enabled.yaml"
            with open(state_file, "w") as f:
                yaml.dump(self.state[mode], f)
        logger.info("✅ State persisted")
    
    def enable_symbol(self, symbol: str, mode: str) -> bool:
        """Telegram: /enable RELIANCE live"""
        symbol = symbol.upper()
        if symbol not in self.symbols:
            return False
        
        if symbol not in self.state[mode]:
            self.state[mode].append(symbol)
            self.save_state()
            logger.info(f"✅ {symbol} enabled for {mode}")
            return True
        return False
    
    def disable_symbol(self, symbol: str, mode: str) -> bool:
        """Telegram: /disable RELIANCE backtest"""
        symbol = symbol.upper()
        if symbol in self.state[mode]:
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
        return list(self.symbols.keys())
    
    def load_mode_config(self, mode: str) -> Dict:
        """Load configuration for specific mode."""
        config_file = self.config_dir / f"{mode}.yaml"
        if config_file.exists():
            with open(config_file, "r") as f:
                return yaml.safe_load(f)
        raise FileNotFoundError(f"Config not found: {config_file}")
    
    # Lazy loading for engines
    @property
    def data_engine(self):
        if self.data_loader is None:
            from .data_loader import DataLoader
            self.data_loader = DataLoader(self.data_dir)
        return self.data_loader
    
    @property
    def risk_engine(self):
        if self.risk_engine is None:
            from .risk import RiskEngine
            self.risk_engine = RiskEngine()
        return self.risk_engine
    
    @property
    def instruments(self):
        if self.instruments is None:
            from .instruments import Instruments
            self.instruments = Instruments(self.symbols)
        return self.instruments

# Global core instance
core = UniversalCore()

# Quick API for Telegram controllers
def enable_symbol(symbol: str, mode: str) -> bool:
    return core.enable_symbol(symbol, mode)

def disable_symbol(symbol: str, mode: str) -> bool:
    return core.disable_symbol(symbol, mode)

def get_enabled_symbols(mode: str) -> List[str]:
    return core.get_enabled_symbols(mode)

def get_symbol_info(symbol: str) -> Dict[str, Any]:
    return core.get_symbol_info(symbol)
