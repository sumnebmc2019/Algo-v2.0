# strategies/base.py
"""
Universal Strategy Base Class v4.0
All strategies inherit → consistent interface → plug & play
5EMA, Supertrend, RSI, YOUR_strategy → same API
"""

import pandas as pd
import numpy as np
import talib
from typing import Dict, List, Any, Optional
from abc import ABC, abstractmethod
from dataclasses import dataclass
import pandas_ta as ta
from loguru import logger

from core import core, data_loader, risk_engine, logger_engine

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
    """Universal strategy base class - ALL strategies inherit."""
    
    def __init__(self, config: Dict = None):
        self.config = config or {}
        self.name = self.__class__.__name__.lower().replace('strategy', '')
        self.indicators = {}
        
        # Default risk-reward
        self.default_risk_reward = self.config.get('risk_reward', 3.0)
    
    def prepare_indicators(self, data: pd.DataFrame) -> pd.DataFrame:
        """Add technical indicators to dataframe."""
        df = data.copy()
        
        # Core indicators (all strategies)
        df['ema_5'] = talib.EMA(df['close'], timeperiod=5)
        df['ema_15'] = talib.EMA(df['close'], timeperiod=15)
        df['ema_20'] = talib.EMA(df['close'], timeperiod=20)
        df['rsi'] = talib.RSI(df['close'], timeperiod=14)
        df['volume_sma'] = talib.SMA(df['volume'], timeperiod=20)
        
        # Volatility
        df['atr'] = talib.ATR(df['high'], df['low'], df['close'], timeperiod=14)
        df['bb_upper'], df['bb_middle'], df['bb_lower'] = talib.BBANDS(df['close'])
        
        # Momentum
        df['macd'], df['macd_signal'], df['macd_hist'] = talib.MACD(df['close'])
        
        self.indicators = df
        return df
    
    @abstractmethod
    def generate_signal(self, data: pd.DataFrame, symbol: str) -> Optional[StrategySignal]:
        """Generate trading signal - MUST implement."""
        pass
    
    def calculate_stop_target(self, price: float, atr: float, direction: str) -> tuple:
        """Calculate SL/Target using ATR-based position sizing."""
        atr_multiplier_sl = self.config.get('atr_sl_multiplier', 2.0)
        risk_reward = self.config.get('risk_reward', 3.0)
        
        if direction == 'LONG':
            stop_loss = price - (atr * atr_multiplier_sl)
            target = price + (atr * atr_multiplier_sl * risk_reward)
        else:  # SHORT
            stop_loss = price + (atr * atr_multiplier_sl)
            target = price - (atr * atr_multiplier_sl * risk_reward)
        
        return stop_loss, target
    
    def volume_filter(self, idx: int, min_multiplier: float = 1.2) -> bool:
        """Volume confirmation filter."""
        current_volume = self.indicators['volume'].iloc[idx]
        avg_volume = self.indicators['volume_sma'].iloc[idx]
        return current_volume > avg_volume * min_multiplier
    
    def rsi_filter(self, idx: int, direction: str) -> bool:
        """RSI momentum filter."""
        rsi = self.indicators['rsi'].iloc[idx]
        if direction == 'LONG':
            return 30 < rsi < 70  # Not oversold/overbought
        else:
            return 30 < rsi < 70
    
    def trend_filter(self, idx: int) -> str:
        """Determine trend direction."""
        ema_5 = self.indicators['ema_5'].iloc[idx]
        ema_20 = self.indicators['ema_20'].iloc[idx]
        
        if ema_5 > ema_20:
            return 'BULLISH'
        elif ema_5 < ema_20:
            return 'BEARISH'
        return 'NEUTRAL'
    
    def calculate_confidence(self, idx: int, signal_strength: float) -> float:
        """Calculate signal confidence (0-1)."""
        confidence = 0.5  # Base
        
        # Volume confirmation
        if self.volume_filter(idx, 1.5):
            confidence += 0.15
        
        # Trend alignment
        trend = self.trend_filter(idx)
        if signal_strength > 0 and trend == 'BULLISH':
            confidence += 0.2
        elif signal_strength < 0 and trend == 'BEARISH':
            confidence += 0.2
        
        # RSI confirmation
        rsi = self.indicators['rsi'].iloc[idx]
        if 40 < rsi < 60:
            confidence += 0.1
        
        return min(confidence, 1.0)
    
    def get_metadata(self) -> Dict:
        """Strategy metadata for Telegram display."""
        return {
            'name': self.name,
            'description': getattr(self, '__doc__', 'Custom strategy'),
            'version': '1.0',
            'risk_reward': self.default_risk_reward,
            'min_confidence': self.config.get('min_confidence', 0.6)
        }

# Utility functions for strategy development
def log_signal(symbol: str, signal: StrategySignal):
    """Log strategy signal."""
    logger_engine.log_signal(
        symbol=symbol,
        action=signal.action,
        confidence=signal.confidence,
        price=signal.entry_price
    )

def risk_check(symbol: str, signal: StrategySignal, capital: float = 100000):
    """Risk engine approval."""
    return risk_engine.approve_trade(
        symbol=symbol,
        action=signal.action,
        entry_price=signal.entry_price,
        stop_loss=signal.stop_loss,
        capital=capital
    )
