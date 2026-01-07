# core/config.py - Loads ALL 3 YAMLs + Merges Perfectly
import yaml
from pathlib import Path
from . import secrets
from loguru import logger

class ConfigManager:
    def __init__(self):
        self.configs = {}
        self.load_all()
    
    def load_all(self):
        """Load live.yaml + backtest.yaml + secrets.yaml."""
        self.configs['live'] = self._load('config/live.yaml')
        self.configs['backtest'] = self._load('config/backtest.yaml')
        self.configs['secrets'] = secrets  # From secrets.py
        
        # Merge broker secrets into live config
        if 'brokers' in self.configs['live']:
            for broker, settings in self.configs['live']['brokers'].items():
                if broker in self.configs['secrets'].broker:
                    self.configs['live']['brokers'][broker].update(
                        self.configs['secrets'].broker[broker]
                    )
    
    def _load(self, path: str):
        """Safe YAML loader."""
        file = Path(path)
        if not file.exists():
            logger.warning(f"❌ Missing: {path}")
            return {}
        try:
            with open(file) as f:
                return yaml.safe_load(f) or {}
        except:
            logger.error(f"❌ Invalid YAML: {path}")
            return {}
    
    def get(self, config_type: str, key_path: str, default=None):
        """Get config: config.get('live.trading.risk_per_trade')"""
        data = self.configs.get(config_type, {})
        keys = key_path.split('.')
        for key in keys:
            data = data.get(key, {})
        return data if data != {} else default

# Global instance
config = ConfigManager()
