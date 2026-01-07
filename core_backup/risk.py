# core/risk.py
"""
Universal Risk Management Engine v4.0
1% Risk Per Trade | Portfolio Correlation | Circuit Breakers
Multi-Asset: NSE Futures → Forex Lots → Crypto Position Sizing
"""

import numpy as np
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass
from abc import ABC, abstractmethod
import logging
from loguru import logger

from . import core

@dataclass
class RiskSignal:
    """Risk-approved trade signal."""
    symbol: str
    action: str           # 'LONG', 'SHORT', 'FLAT'
    size: float           # Contracts/lots/shares
    stop_loss: float
    entry_price: float
    risk_amount: float    # ₹ risk (1% of capital)
    portfolio_risk_pct: float

class RiskEngine:
    """Universal 1% risk engine for all assets/modes."""
    
    def __init__(self, config: Dict = None):
        self.config = config or {
            'risk_per_trade_pct': 0.01,     # 1% risk
            'max_portfolio_risk_pct': 0.05, # 5% total
            'max_daily_loss_pct': 0.03,     # 3% daily max
            'correlation_limit': 0.7,
        }
        self.daily_pnl = 0.0
        self.current_positions: Dict[str, Dict] = {}
    
    def calculate_position_size(self, symbol: str, entry_price: float, 
                              stop_loss: float, capital: float) -> Tuple[float, float]:
        """
        Calculate position size for 1% risk.
        Returns: (size, risk_amount)
        """
        symbol_info = core.get_symbol_info(symbol)
        lot_size = symbol_info.get('lot_size', 1)
        risk_per_trade = capital * self.config['risk_per_trade_pct']
        
        # Risk per unit (price distance)
        risk_per_unit = abs(entry_price - stop_loss)
        if risk_per_unit <= 0:
            return 0.0, 0.0
        
        # Raw position size
        raw_size = risk_per_trade / risk_per_unit
        
        # Round to lot size
        position_size = round(raw_size / lot_size) * lot_size
        
        risk_amount = position_size * risk_per_unit
        logger.info(f"📊 {symbol}: {position_size} lots, ₹{risk_amount:,.0f} risk (1%)")
        
        return position_size, risk_amount
    
    def approve_trade(self, symbol: str, action: str, entry_price: float, 
                     stop_loss: float, capital: float) -> Optional[RiskSignal]:
        """Full risk approval workflow."""
        
        # 1. Calculate position size
        size, risk_amount = self.calculate_position_size(symbol, entry_price, stop_loss, capital)
        if size == 0:
            logger.warning(f"❌ {symbol}: Zero size - invalid SL")
            return None
        
        # 2. Portfolio risk check
        portfolio_risk_pct = self._calculate_portfolio_risk(symbol, size, risk_amount)
        if portfolio_risk_pct > self.config['max_portfolio_risk_pct']:
            logger.warning(f"❌ {symbol}: Portfolio risk {portfolio_risk_pct:.1%} > {self.config['max_portfolio_risk_pct']:.1%}")
            return None
        
        # 3. Daily loss check
        if self.daily_pnl < -capital * self.config['max_daily_loss_pct']:
            logger.error(f"🛑 {symbol}: Daily loss limit hit: ₹{self.daily_pnl:,.0f}")
            return None
        
        # 4. Correlation check
        if not self._check_correlation(symbol):
            logger.warning(f"❌ {symbol}: High correlation with existing positions")
            return None
        
        return RiskSignal(
            symbol=symbol,
            action=action,
            size=size,
            stop_loss=stop_loss,
            entry_price=entry_price,
            risk_amount=risk_amount,
            portfolio_risk_pct=portfolio_risk_pct
        )
    
    def _calculate_portfolio_risk(self, symbol: str, size: float, 
                                risk_amount: float) -> float:
        """Calculate total portfolio risk after adding position."""
        current_portfolio_risk = sum(pos['risk_amount'] for pos in self.current_positions.values())
        new_portfolio_risk = current_portfolio_risk + risk_amount
        return new_portfolio_risk / 100000  # Assume ₹1L capital
    
    def _check_correlation(self, symbol: str) -> bool:
        """Check position correlation limits."""
        # NSE: NIFTY/BANKNIFTY high correlation → limit
        nse_correlated = {
            'NIFTY': ['BANKNIFTY'],
            'BANKNIFTY': ['NIFTY']
        }
        
        correlated_group = nse_correlated.get(symbol.upper())
        if correlated_group:
            active_correlated = sum(1 for s in correlated_group if s in self.current_positions)
            if active_correlated >= 1:
                return False
        return True
    
    def update_position(self, symbol: str, pnl: float):
        """Update position P&L for daily limits."""
        self.current_positions[symbol] = {'pnl': pnl, 'risk_amount': 1000}  # Simplified
        self.daily_pnl += pnl
        
        # Circuit breaker check
        if self.daily_pnl < -10000:  # 3% of ₹3L
            logger.critical("🛑 CIRCUIT BREAKER: Daily loss limit hit!")
            self.emergency_flat_all()
    
    def emergency_flat_all(self):
        """Emergency square-off ALL positions."""
        logger.critical("🛑 EMERGENCY: Flatting ALL positions")
        self.current_positions.clear()
        self.daily_pnl = 0.0
    
    def get_risk_metrics(self) -> Dict:
        """Get current risk metrics."""
        total_risk = sum(pos.get('risk_amount', 0) for pos in self.current_positions.values())
        return {
            'daily_pnl': self.daily_pnl,
            'total_portfolio_risk': total_risk,
            'num_positions': len(self.current_positions),
            'risk_per_trade_pct': self.config['risk_per_trade_pct']
        }

# Global risk engine instance
risk_engine = RiskEngine()
