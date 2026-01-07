# strategies/five_ema.py
"""
Power-of-Stocks 5EMA Strategy v4.0
5-minute SHORTS (scalping) + 15-minute LONGS (swing)
R:R 1:3 | Volume + RSI filters | Multi-asset optimized
NSE F&O → Forex → Crypto ready
"""

import pandas as pd
import numpy as np
import talib
from typing import Optional
from strategies.base import BaseStrategy, StrategySignal
from loguru import logger

class FiveEMAStrategy(BaseStrategy):
    """5EMA Power Strategy - Fast scalping + swing combination."""
    
    def __init__(self, config: dict = None):
        super().__init__(config or {
            'fast_ema': 5,           # Scalping shorts
            'slow_ema': 15,          # Swing longs  
            'risk_reward': 3.0,      # 1:3 R:R
            'atr_sl_multiplier': 1.5, # Tight SL for scalping
            'volume_multiplier': 1.3,
            'min_confidence': 0.65,
            'max_trades_per_hour': 3
        })
    
    def generate_signal(self, data: pd.DataFrame, symbol: str) -> Optional[StrategySignal]:
        """Generate 5EMA signals with multi-timeframe logic."""
        df = self.prepare_indicators(data)
        
        # Check last 3 bars for signals (avoid spam)
        for i in range(len(df)-3, len(df)):
            if pd.isna(df['ema_5'].iloc[i]) or pd.isna(df['ema_15'].iloc[i]):
                continue
            
            current_price = df['close'].iloc[i]
            atr = df['atr'].iloc[i]
            
            # === 5-MINUTE SHORT SCALPING (Fast EMA breakdown) ===
            if (self._is_short_scalp_signal(df, i)):
                stop_loss, target = self.calculate_stop_target(current_price, atr, 'SHORT')
                
                signal = StrategySignal(
                    action='SHORT',
                    confidence=self._calculate_short_confidence(df, i),
                    entry_price=current_price,
                    stop_loss=stop_loss,
                    target=target,
                    reason='5m_short_scalp',
                    filters_passed=['volume', 'rsi', 'trend']
                )
                
                logger.info(f"📉 SHORT scalp {symbol}: {current_price:.0f} | SL:{stop_loss:.0f} | T:{target:.0f}")
                return signal
            
            # === 15-MINUTE LONG SWING (Slow EMA breakout) ===
            elif (self._is_long_swing_signal(df, i)):
                stop_loss, target = self.calculate_stop_target(current_price, atr, 'LONG')
                
                signal = StrategySignal(
                    action='LONG',
                    confidence=self._calculate_long_confidence(df, i),
                    entry_price=current_price,
                    stop_loss=stop_loss,
                    target=target,
                    reason='15m_long_swing',
                    filters_passed=['volume', 'ema_cross', 'trend']
                )
                
                logger.info(f"📈 LONG swing {symbol}: {current_price:.0f} | SL:{stop_loss:.0f} | T:{target:.0f}")
                return signal
        
        return None
    
    def _is_short_scalp_signal(self, df: pd.DataFrame, idx: int) -> bool:
        """5-minute SHORT scalping conditions."""
        ema_5 = df['ema_5'].iloc[idx]
        ema_15 = df['ema_15'].iloc[idx]
        
        # Fast EMA crosses BELOW slow EMA (5m breakdown)
        ema_bearish_cross = (ema_5 < ema_15 and 
                           df['ema_5'].iloc[idx-1] >= df['ema_15'].iloc[idx-1])
        
        # Price rejects upper Bollinger Band
        price_rejection = df['close'].iloc[idx] < df['bb_upper'].iloc[idx]
        
        # Volume spike confirmation
        volume_spike = self.volume_filter(idx, self.config['volume_multiplier'])
        
        # RSI momentum (not oversold)
        rsi_ok = self.rsi_filter(idx, 'SHORT')
        
        return (ema_bearish_cross and price_rejection and 
                volume_spike and rsi_ok)
    
    def _is_long_swing_signal(self, df: pd.DataFrame, idx: int) -> bool:
        """15-minute LONG swing conditions."""
        ema_5 = df['ema_5'].iloc[idx]
        ema_15 = df['ema_15'].iloc[idx]
        
        # Fast EMA crosses ABOVE slow EMA (15m breakout)
        ema_bullish_cross = (ema_5 > ema_15 and 
                           df['ema_5'].iloc[idx-1] <= df['ema_15'].iloc[idx-1])
        
        # Price above key EMAs (trend confirmation)
        price_above_emas = (df['close'].iloc[idx] > ema_5 > df['ema_20'].iloc[idx])
        
        # Volume confirmation
        volume_ok = self.volume_filter(idx, self.config['volume_multiplier'])
        
        # Trend filter (bullish)
        trend_bullish = self.trend_filter(idx) == 'BULLISH'
        
        return (ema_bullish_cross and price_above_emas and 
            volume_ok and trend_bullish)
    
    def _calculate_short_confidence(self, df: pd.DataFrame, idx: int) -> float:
        """Short signal confidence scoring."""
        confidence = 0.6  # Base for valid short
        
        # Stronger EMA separation = higher confidence
        ema_separation = abs(df['ema_5'].iloc[idx] - df['ema_15'].iloc[idx])
        if ema_separation > df['atr'].iloc[idx] * 0.5:
            confidence += 0.15
        
        # Bearish momentum (MACD)
        if df['macd'].iloc[idx] < df['macd_signal'].iloc[idx]:
            confidence += 0.1
        
        # Volume strength
        if self.volume_filter(idx, 1.5):
            confidence += 0.1
        
        return min(confidence, 1.0)
    
    def _calculate_long_confidence(self, df: pd.DataFrame, idx: int) -> float:
        """Long signal confidence scoring."""
        confidence = 0.65  # Base for swing
        
        # EMA slope strength
        ema_5_slope = (df['ema_5'].iloc[idx] - df['ema_5'].iloc[idx-3]) / 3
        if ema_5_slope > 0:
            confidence += 0.15
        
        # Bullish MACD crossover
        if (df['macd'].iloc[idx] > df['macd_signal'].iloc[idx] and
            df['macd'].iloc[idx-1] <= df['macd_signal'].iloc[idx-1]):
            confidence += 0.15
        
        return min(confidence, 1.0)
    
    def get_metadata(self) -> Dict:
        """Strategy metadata for Telegram."""
        return {
            'name': 'five_ema',
            'description': '5m SHORT scalps + 15m LONG swings (R:R 1:3)',
            'version': '4.0',
            'best_timeframe': '5min',
            'markets': ['NSE', 'FOREX', 'CRYPTO'],
            'risk_reward': self.config.get('risk_reward', 3.0),
            'win_rate_target': '65%'
        }
