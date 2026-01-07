# core/instruments.py
"""
Universal Instruments Engine v4.0
Symbol resolution + token mapping + broker adapters
NSE SmartAPI tokens → CCXT symbols → Yahoo tickers
"""

import yaml
from pathlib import Path
from typing import Dict, List, Any, Optional
from datetime import datetime
from loguru import logger

from . import core

class Instruments:
    """Universal symbol resolution across all brokers/markets."""
    
    def __init__(self, symbols_config: Dict = None):
        self.symbols = symbols_config or core.symbols
        self.token_cache = {}
        self._load_smartapi_tokens()
    
    def _load_smartapi_tokens(self):
        """Load Angel One SmartAPI token mapping."""
        token_file = Path("data/angel/OpenAPIScripMaster.json")
        if token_file.exists():
            import json
            with open(token_file) as f:
                raw_tokens = json.load(f)
            
            for item in raw_tokens:
                symbol = item.get('name', '').upper()
                token = item.get('token', '')
                if symbol in self.symbols:
                    self.symbols[symbol]['token'] = token
                    self.token_cache[symbol] = token
            logger.info(f"✅ Loaded SmartAPI tokens for {len(self.token_cache)} symbols")
    
    def get_broker_symbol(self, symbol: str, broker: str) -> Dict[str, str]:
        """
        Convert universal symbol → broker-specific format.
        NIFTY → SmartAPI: token=1234, tradingsymbol='NIFTY25JAN...'
        """
        symbol_info = self.symbols.get(symbol.upper(), {})
        broker = broker.lower()
        
        if broker == 'angelone':
            return {
                'token': symbol_info.get('token', '0'),
                'tradingsymbol': symbol_info.get('name', symbol),
                'exchange': 'NSE'
            }
        elif broker == 'binance':
            return {
                'symbol': symbol.lower(),  # BTCUSDT → btcusdt
                'market': 'spot'
            }
        elif broker == 'oanda':
            return {
                'instrument': symbol,  # EURUSD
                'granularity': 'M5'
            }
        else:
            return {'symbol': symbol}
    
    def resolve_lot_size(self, symbol: str) -> int:
        """Get lot size for position sizing."""
        return self.symbols.get(symbol.upper(), {}).get('lot_size', 1)
    
    def resolve_tick_size(self, symbol: str) -> float:
        """Get minimum price movement."""
        return self.symbols.get(symbol.upper(), {}).get('tick_size', 0.01)
    
    def get_market_hours(self, symbol: str) -> Dict:
        """Get trading hours for symbol."""
        symbol_info = self.symbols.get(symbol.upper(), {})
        market = symbol_info.get('market', 'NSE')
        
        market_info = core.symbols.get('markets', {}).get(market, {})
        return market_info.get('market_hours', {'24x7': True})
    
    def is_market_open(self, symbol: str, dt: datetime = None) -> bool:
        """Check if market is open for symbol."""
        if dt is None:
            dt = datetime.now()
        
        symbol_info = self.symbols.get(symbol.upper(), {})
        market = symbol_info.get('market', 'NSE')
        
        hours = self.get_market_hours(symbol)
        
        if hours.get('24x7'):
            return True
        
        # NSE: 09:15-15:30 IST
        start_time = dt.replace(hour=9, minute=15, second=0, microsecond=0)
        end_time = dt.replace(hour=15, minute=30, second=0, microsecond=0)
        
        return start_time <= dt <= end_time
    
    def get_symbol_metadata(self, symbol: str) -> Dict[str, Any]:
        """Complete symbol metadata."""
        base_info = core.get_symbol_info(symbol)
        return {
            'lot_size': self.resolve_lot_size(symbol),
            'tick_size': self.resolve_tick_size(symbol),
            'market': base_info.get('market', 'NSE'),
            'broker': base_info.get('broker', 'angelone'),
            'data_source': base_info.get('data_source', 'csv'),
            'base_price': base_info.get('base_price', 1000),
            'broker_symbol': self.get_broker_symbol(symbol, base_info.get('broker', 'angelone')),
            'market_open': self.is_market_open(symbol)
        }
    
    def validate_symbol(self, symbol: str) -> bool:
        """Validate symbol exists in universe."""
        return symbol.upper() in self.symbols
    
    def search_symbols(self, query: str, market: str = None) -> List[str]:
        """Search symbols (Telegram: /list_symbols banknifty)."""
        query = query.upper()
        results = []
        
        for symbol, info in self.symbols.items():
            if query in symbol:
                if market is None or info.get('market') == market:
                    results.append(symbol)
        
        return results[:20]  # Limit for Telegram
    
    def get_all_symbols_by_market(self, market: str) -> List[str]:
        """Get all symbols for market."""
        market_symbols = []
        for symbol, info in self.symbols.items():
            if info.get('market') == market:
                market_symbols.append(symbol)
        return market_symbols

# Global instruments instance
instruments = Instruments()
