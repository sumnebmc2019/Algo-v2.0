```markdown
# 🚀 Universal Algo Trading v4.0 - PLUG & PLAY

**NSE(2600+) → Forex → Crypto → Commodities | Backtest → Paper → Live**

## 🎯 WORLD-CLASS FEATURES
```
✅ MULTI-ASSET: NSE F&O, Forex majors, Crypto spot/futures, MCX
✅ 5EMA STRATEGY: 5m shorts + 15m longs (R:R 1:3)
✅ PLUGGABLE: Brokers/Strategies/Data Sources (2 lines each)
✅ TELEGRAM CONTROL: /enable RELIANCE /status /flat_all
✅ 1% RISK ENGINE: Auto lot-sizing + circuit breakers
✅ 3 MODES: Backtest → Paper → Live (seamless)
✅ DATA: CSV(Your data) + SmartAPI + CCXT + Yahoo
✅ PRODUCTION: Ubuntu + tmux + systemd ready
```

## 🏃 5-MINUTE START
```bash
pip install -r requirements.txt
mkdir -p {data,reports,state,logs,core,strategies,controllers}
python run_backtest.py          # Test 5EMA on NIFTY
python run_live.py              # Live + Telegram control
```

## 📱 TELEGRAM COMMANDS
```
🔍 SYMBOLS: /list_symbols /enable RELIANCE live /list_crypto
📥 DATA: /download NIFTY 2024 /download_all
📈 BACKTEST: /bt_status /bt_next_window /bt_results  
💰 LIVE: /status /flat_all /set_risk 0.02 /trade_on
🌍 ASSETS: /list_nse /list_forex /list_crypto
🆘 EMERGENCY: /emergency_stop
```

## 🏗️ ARCHITECTURE (20 Files)
```
first_algo/
├── config/           # symbols.yaml, backtest.yaml, live.yaml
├── core/            # data_loader.py, risk.py, state.py
├── strategies/      # five_ema.py (pluggable ✅)
├── controllers/     # Telegram panels
├── run_*.py         # Backtest/Paper/Live runners
├── data/            # YOUR CSV data
└── reports/         # Trade logs + HTML
```

## 🚀 PRODUCTION DEPLOY
```bash
# Ubuntu 22.04 VM
chmod +x setup.sh
./setup.sh
tmux new -s trading -d 'python run_live.py'
tmux attach -t trading
```

## 🌍 EXTENDABLE DESIGN
```
➕ NEW BROKER?     → brokers/angelone.py (2 lines)
➕ NEW STRATEGY?   → strategies/my_strategy.py
➕ NEW DATA?       → data_providers/csv.py
➕ NEW ASSET?      → config/symbols.yaml
```
```
