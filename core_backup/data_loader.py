# core/data_loader.py
"""
Universal Data Loader v4.0 - Multi-Source Multi-Asset
CSV(Your data) → SmartAPI → CCXT(Crypto/Forex) → yfinance
Telegram: /download NIFTY 2024 → auto-creates data/NIFTY/2024/
"""

import os
import pandas as pd
import numpy as np
from pathlib import Path
from typing import Dict, List, Optional, Union
from datetime import datetime, timedelta
import yaml
import logging
from loguru import logger

import yfinance as yf
import ccxt

from . import core

class DataLoader:
    """Universal data engine for all assets/modes/sources."""
    
    def __init__(self, data_dir: str = "data"):
        self.data_dir = Path(data_dir)
        self.data_dir.mkdir(exist_ok=True)
        self.exchanges = {}
        self._init_exchanges()
    
    def _init_exchanges(self):
        """Initialize exchange connections."""
        # CCXT for crypto/forex
        try:
            self.exchanges['binance'] = ccxt.binance({'sandbox': True})
            self.exchanges['oanda'] = ccxt.oanda({'sandbox': True})
            logger.info("✅ CCXT exchanges initialized")
        except Exception as e:
            logger.warning(f"CCXT init failed: {e}")
    
    def load_data(self, symbol: str, timeframe: str = "5m", 
                  start_date: str = None, end_date: str = None) -> pd.DataFrame:
        """
        Universal data loader - tries all sources in priority order.
        Returns OHLCV DataFrame with columns: timestamp, open, high, low, close, volume
        """
        symbol_info = core.get_symbol_info(symbol)
        data_source = symbol_info.get('data_source', 'csv')
        data_path = symbol_info.get('data_path', f"data/{symbol}")
        
        # Priority order: CSV → SmartAPI → CCXT → Yahoo
        sources = ['csv', 'smartapi', 'ccxt', 'yfinance']
        
        for source in sources:
            try:
                logger.info(f"📥 Loading {symbol} from {source}")
                df = self._load_from_source(symbol, source, timeframe, start_date, end_date, data_path)
                if df is not None and not df.empty:
                    logger.info(f"✅ Loaded {len(df)} bars of {symbol} from {source}")
                    return self._standardize_dataframe(df)
            except Exception as e:
                logger.warning(f"❌ {source} failed for {symbol}: {e}")
                continue
        
        logger.error(f"❌ No data available for {symbol}")
        return self._generate_sample_data(symbol, timeframe)
    
    def _load_from_source(self, symbol: str, source: str, timeframe: str, 
                         start_date: str, end_date: str, data_path: str) -> pd.DataFrame:
        """Load from specific source."""
        if source == 'csv':
            return self._load_csv_data(symbol, data_path, timeframe)
        elif source == 'smartapi':
            return self._load_smartapi_data(symbol, timeframe, start_date, end_date)
        elif source == 'ccxt':
            return self._load_ccxt_data(symbol, timeframe)
        elif source == 'yfinance':
            return self._load_yfinance_data(symbol, timeframe, start_date, end_date)
        return None
    
    def _load_csv_data(self, symbol: str, data_path: str, timeframe: str) -> pd.DataFrame:
        """Load YOUR existing CSV data (NIFTY/HDFCBANK/etc)."""
        data_path = Path(data_path)
        
        # Find latest year data
        year_dirs = [d for d in data_path.glob("*") if d.is_dir()]
        if not year_dirs:
            return None
        
        latest_year = max(year_dirs)
        csv_files = list(latest_year.glob(f"{symbol}*.csv"))
        
        if not csv_files:
            return None
        
        df = pd.read_csv(csv_files[0])
        required_cols = ['timestamp', 'open', 'high', 'low', 'close', 'volume']
        
        # Handle different CSV formats
        if 'Date' in df.columns or 'datetime' in df.columns:
            df['timestamp'] = pd.to_datetime(df['Date'].fillna(df['datetime']))
            df = df.drop(['Date', 'datetime'], axis=1, errors='ignore')
        
        return df[required_cols]
    
    def _load_smartapi_data(self, symbol: str, timeframe: str, 
                           start_date: str, end_date: str) -> pd.DataFrame:
        """Angel One SmartAPI historical data (pseudo-code)."""
        try:
            from smartapi import SmartConnect
            obj = SmartConnect(api_key="demo")
            symbol_info = core.get_symbol_info(symbol)
            
            data = obj.getCandleData(
                symbolToken=symbol_info['token'],
                interval="FIVE_MINUTE",
                fromDate=start_date,
                toDate=end_date
            )
            
            df = pd.DataFrame(data['data'], 
                            columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])
            df['timestamp'] = pd.to_datetime(df['timestamp'], unit='s')
            return df
        except:
            return None
    
    def _load_ccxt_data(self, symbol: str, timeframe: str) -> pd.DataFrame:
        """Crypto/Forex via CCXT."""
        try:
            market = symbol.lower()  # BTCUSDT → btcusdt
            exchange = self.exchanges.get('binance')
            ohlcv = exchange.fetch_ohlcv(market, timeframe='5m', limit=1000)
            
            df = pd.DataFrame(ohlcv, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])
            df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms')
            return df
        except:
            return None
    
    def _load_yfinance_data(self, symbol: str, timeframe: str, 
                           start_date: str, end_date: str) -> pd.DataFrame:
        """Yahoo Finance fallback."""
        try:
            if symbol == 'NIFTY':
                ticker = yf.Ticker("^NSEI")
            else:
                ticker = yf.Ticker(f"{symbol}.NS")
            
            df = ticker.history(start=start_date, end=end_date, interval="5m")
            df.reset_index(inplace=True)
            df.columns = ['timestamp', 'open', 'high', 'low', 'close', 'volume']
            return df
        except:
            return None
    
    def _standardize_dataframe(self, df: pd.DataFrame) -> pd.DataFrame:
        """Ensure standard OHLCV format."""
        df = df.copy()
        df['timestamp'] = pd.to_datetime(df['timestamp'])
        df = df.sort_values('timestamp').reset_index(drop=True)
        df = df[['timestamp', 'open', 'high', 'low', 'close', 'volume']]
        return df
    
    def _generate_sample_data(self, symbol: str, timeframe: str) -> pd.DataFrame:
        """Generate realistic sample data when all sources fail."""
        logger.warning(f"📝 Generating sample data for {symbol}")
        
        dates = pd.date_range("2025-01-01 09:15", periods=5000, freq="5min")
        base_price = core.get_symbol_info(symbol).get('base_price', 1000)
        
        np.random.seed(42)
        price = base_price
        data = []
        
        for ts in dates:
            change_pct = np.random.normal(0, 0.002)  # 0.2% volatility
            price *= (1 + change_pct)
            price = max(price, 50)
            
            data.append({
                'timestamp': ts,
                'open': price,
                'high': price * 1.002,
                'low': price * 0.998, 
                'close': price * (1 + np.random.normal(0, 0.0005)),
                'volume': np.random.randint(1000, 100000)
            })
        
        return pd.DataFrame(data)
    
    def download_historical(self, symbol: str, year: int) -> bool:
        """Telegram: /download NIFTY 2024"""
        symbol_dir = self.data_dir / symbol / str(year)
        symbol_dir.mkdir(parents=True, exist_ok=True)
        
        start_date = f"{year}-01-01"
        end_date = f"{year}-12-31"
        
        df = self.load_data(symbol, start_date=start_date, end_date=end_date)
        if df is not None:
            csv_path = symbol_dir / f"{symbol}_{year}_5min.csv"
            df.to_csv(csv_path, index=False)
            logger.info(f"✅ Saved {symbol} {year} to {csv_path}")
            return True
        return False

# Global data loader instance
data_loader = DataLoader()
