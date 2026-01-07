# strategies/__init__.py
"""
Pluggable Strategy Framework v4.0
Add new strategy in 1 file → auto-discovered → Telegram selectable
five_ema.py → supertrend.py → YOUR_strategy.py
"""

from typing import Dict, List, Any, Optional
from abc import ABC, abstractmethod
import importlib
from pathlib import Path
from dataclasses import dataclass
from loguru import logger
import pandas as pd
# ✅ FIXED: Import only core (no risk_engine/data_loader)
from core import core

@dataclass
class StrategySignal:
    """Universal strategy signal format."""
    action: str              # 'LONG', 'SHORT', 'FLAT'
    confidence: float        # 0.0 - 1.0
    entry_price: float
    stop_loss: float
    target: float
    reason: str              # 'EMA_cross', 'volume_spike'
    filters_passed: List[str]

class BaseStrategy(ABC):
    """Universal strategy base class."""
    
    def __init__(self, config: Dict = None):
        self.config = config or {}
        self.name = self.__class__.__name__.lower()
    
    @abstractmethod
    def generate_signal(self, data: pd.DataFrame, symbol: str) -> Optional[StrategySignal]:
        """Generate trading signal from OHLCV data."""
        pass
    
    def get_metadata(self) -> Dict:
        """Strategy metadata for Telegram display."""
        return {
            'name': self.name,
            'description': self.__doc__ or 'Custom strategy',
            'version': '1.0',
            'author': 'Universal Algo v4.0'
        }

class StrategyRegistry:
    """Auto-discover and manage pluggable strategies."""
    
    def __init__(self):
        self.strategies = {}
        self._load_strategies()
    
    def _load_strategies(self):
        """Auto-discover strategies in strategies/ directory."""
        strategies_dir = Path(__file__).parent
        
        for file_path in strategies_dir.glob("*.py"):
            if file_path.stem not in ['__init__', 'base']:
                try:
                    module_name = file_path.stem
                    module = importlib.import_module(f"strategies.{module_name}")
                    
                    # Find strategy class
                    for attr_name in dir(module):
                        attr = getattr(module, attr_name)
                        if (isinstance(attr, type) and 
                            issubclass(attr, BaseStrategy) and 
                            attr != BaseStrategy):
                            
                            strategy = attr()
                            self.strategies[strategy.name] = strategy
                            logger.info(f"✅ Loaded strategy: {strategy.name}")
                            break
                except Exception as e:
                    logger.warning(f"Failed to load {file_path.stem}: {e}")
    
    def get_strategy(self, name: str) -> Optional[BaseStrategy]:
        """Get strategy by name (Telegram: /strategy five_ema)."""
        return self.strategies.get(name.lower())
    
    def list_strategies(self) -> List[Dict]:
        """List all available strategies."""
        return [
            {
                'name': name,
                'metadata': strategy.get_metadata()
            }
            for name, strategy in self.strategies.items()
        ]
    
    def generate_signal(self, strategy_name: str, data: pd.DataFrame, 
                       symbol: str) -> Optional[StrategySignal]:
        """Generate signal using specific strategy."""
        strategy = self.get_strategy(strategy_name)
        if strategy:
            return strategy.generate_signal(data, symbol)
        return None

# Global strategy registry
strategy_registry = StrategyRegistry()

# Quick API for controllers
def get_strategy(name: str):
    return strategy_registry.get_strategy(name)

def list_strategies():
    return strategy_registry.list_strategies()

def generate_signal(strategy_name: str, data: pd.DataFrame, symbol: str):
    return strategy_registry.generate_signal(strategy_name, data, symbol)
