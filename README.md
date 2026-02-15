# Momentum Scalper

Polymarket BTC momentum trading bot.

## Strategy
- Poll Binance BTC every 3s
- Signal: 0.2%+ move in 45s
- Entry: 20c-65c sweet spot
- Exit: 80c+ (profit), 12c- (stop), 10min (max)

## Steps Completed
- ✅ Step 1: Price Monitor (Binance polling)
- ✅ Step 2: Market Finder (Polymarket Gamma API)
- ✅ Step 3: Position Manager (entries/exits/P&L)
- ✅ Step 4: Paper Trading Mode

## Run Paper Mode
```bash
cd /home/erasumus/momentum-scalper
python3 paper_trader.py
```

## Files
- `price_monitor.py` - Step 1
- `market_finder.py` - Step 2
- `position_manager.py` - Step 3
- `paper_trader.py` - Step 4 (combines all)
- `trades.csv` - Trade log

## Next
- Add live execution (Step 5)
