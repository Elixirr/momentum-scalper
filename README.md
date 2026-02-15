# Momentum Scalper

Polymarket BTC momentum trading bot.

## Strategy
- Poll BTC price from Binance every 3 seconds
- When BTC moves 0.2%+ in 45s, signal to trade
- Enter on Polymarket 15-min BTC markets
- Exit at 80c+ (profit) or 12c- (stop) or 10min max

## Steps
1. ✅ Price Monitor (Binance polling)
2. ⬜ Market Finder (Polymarket Gamma API)
3. ⬜ Position Manager (entries/exits)
4. ⬜ Paper Trading Mode

## Run
```bash
pip install -r requirements.txt
python price_monitor.py
```
