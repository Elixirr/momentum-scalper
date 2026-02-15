# Polymarket BTC Momentum Scalper — Build Skill

## WHAT YOU ARE BUILDING

A Python bot that trades Polymarket BTC 15-minute Up/Down markets by detecting BTC momentum on Binance. It runs 24/7 on a Raspberry Pi, starting with $14 and compounding profits.

## THE STRATEGY (proven by real trader: $9 → $1,468 in 14 days)

Real trader stats from 1,141 trades over 14 days:
- 73% win rate on 347 flip trades
- Average entry price: 45c
- Average winning exit: 82c (+58% ROI)
- Average losing exit: 38c (-37% ROI)  
- Median hold time: 3.5 minutes
- 60% of exits were sells (before expiry), 40% held to expiry
- Most active hours: 10am-1pm ET
- Traded almost exclusively BTC Up/Down 5-15 minute markets

## ARCHITECTURE (4 modules, build in order)

### Module 1: price_monitor.py
- Poll Binance REST API every 3 seconds: https://api.binance.com/api/v3/ticker/price?symbol=BTCUSDT
- Fallback to CoinGecko if Binance fails
- Keep a 45-second rolling window of prices using collections.deque
- Signal = BTC moves 0.2%+ in one direction within the window
- Strong signal = 0.4%+ move
- Verify direction is sustained (split window into thirds, early vs late must agree)
- Cooldown: 30 seconds between signals
- NO external dependencies beyond `requests`

### Module 2: market_finder.py  
- Hit Polymarket Gamma API: https://gamma-api.polymarket.com/markets
- Filter for active BTC Up/Down markets
- Pick the market with 2-15 minutes remaining (enough time to trade, close enough that momentum matters)
- Parse outcomes, prices, and CLOB token IDs
- Cache results for 60 seconds (don't spam the API)
- Return: condition_id, token_id, current price for Up and Down, time remaining

### Module 3: position_manager.py
- Track bankroll (start: $14)
- Position sizing: 25% of bankroll per normal signal, 35% per strong signal
- Max bet: $10, Min bet: $0.50
- Max 2 concurrent positions
- Entry rules: only buy when price is 20c-65c (sweet spot: 30c-55c)
- Exit rules:
  - TAKE PROFIT: our side hits 80c+ → sell
  - STOP LOSS: our side drops below 12c → sell  
  - TIME LIMIT: 10 minutes held → sell at current price
- Track daily P&L, stop trading if daily loss exceeds $5
- Max 30 trades per day circuit breaker
- Log every trade to CSV with: timestamp, direction, entry_price, exit_price, cost, revenue, pnl, exit_reason

### Module 4: main.py (the loop)
```
while True:
    price = price_monitor.get_btc_price()
    price_monitor.add_price(price)
    
    # Check exits on open positions
    for position in open_positions:
        check_exit_conditions(position)
    
    # Check for new signal
    signal = price_monitor.check_momentum()
    if signal:
        market = market_finder.find_active_market(signal.direction)
        if market and can_trade():
            open_position(signal, market)
    
    sleep(3)
```

## PAPER MODE (build this FIRST)

Paper mode simulates trades without touching Polymarket. It:
- Detects real signals from real Binance data
- Finds real active markets on Polymarket
- Simulates entry at the market's current price
- Simulates exit by polling the market price until exit conditions hit
- Logs everything to scalper_trades.csv and scalper_signals.csv

Run with: `python3 main.py`
Run live with: `python3 main.py --live`

Paper mode MUST work before you touch live execution.

## LIVE MODE (build AFTER paper mode proves profitable)

Uses py-clob-client to place real orders:
- pip install py-clob-client
- Requires: PRIVATE_KEY, POLYMARKET_API_KEY, POLYMARKET_SECRET, POLYMARKET_PASSPHRASE
- Store credentials in .env file (NEVER commit to git)
- Buy = place market buy order for the token_id matching our direction
- Sell = place market sell order for our held tokens
- After trade resolves, auto-redeem winning shares

## FILE STRUCTURE

```
momentum-scalper/
├── src/
│   ├── price_monitor.py
│   ├── market_finder.py
│   ├── position_manager.py
│   └── executor.py          (live mode only, build last)
├── main.py
├── config.py                (all constants, thresholds, limits)
├── .env                     (API keys, NEVER commit)
├── .gitignore               (must include .env, __pycache__, *.csv, .DS_Store)
├── requirements.txt         (requests, py-clob-client, python-dotenv)
├── README.md
└── logs/
    ├── scalper_trades.csv
    └── scalper_signals.csv
```

## CONFIG VALUES (put in config.py)

```python
# Price monitoring
POLL_INTERVAL = 3              # seconds
MOMENTUM_WINDOW = 45           # seconds  
MOMENTUM_THRESHOLD = 0.002     # 0.2%
STRONG_MOMENTUM = 0.004        # 0.4%

# Entry
MIN_ENTRY_PRICE = 0.20
MAX_ENTRY_PRICE = 0.65
IDEAL_ENTRY_LOW = 0.30
IDEAL_ENTRY_HIGH = 0.55

# Exit
TAKE_PROFIT = 0.80
STOP_LOSS = 0.12
MAX_HOLD_SECONDS = 600

# Position sizing
BANKROLL = 14.0
BASE_BET_PCT = 0.25
STRONG_BET_PCT = 0.35
MAX_BET = 10.0
MIN_BET = 0.50
MAX_CONCURRENT = 2

# Risk
DAILY_LOSS_LIMIT = 5.0
SIGNAL_COOLDOWN = 30
MAX_TRADES_PER_DAY = 30
```

## CRITICAL RULES

1. NEVER commit .env or API keys to git
2. ALWAYS build paper mode first, test for 2-3 days
3. EVERY trade must be logged to CSV with full details
4. Exit logic runs BEFORE entry logic on every loop iteration
5. If Binance API fails, skip the iteration, don't crash
6. If Polymarket API fails, skip the iteration, don't crash  
7. Wrap everything in try/except with logging — this runs 24/7, crashes cost money
8. Use only `requests` library for HTTP — no async, no websockets, keep it simple
9. The .gitignore MUST include: .env, *.csv, __pycache__/, .DS_Store, logs/
10. Push to GitHub after completing each module

## GIT WORKFLOW

After finishing each module:
```bash
cd /home/erasumus/momentum-scalper
git add -A
git commit -m "Add [module name]"
git push origin main
```

Do NOT tell me you pushed unless `git push` returned a success message.

## BUILD ORDER

Step 1: Create repo structure, .gitignore, requirements.txt, config.py → push
Step 2: Build price_monitor.py with a test script that prints signals → push  
Step 3: Build market_finder.py with a test script that finds active markets → push
Step 4: Build position_manager.py → push
Step 5: Build main.py paper mode → push
Step 6: Run paper mode for testing
Step 7: Build executor.py for live mode (ONLY after paper mode proves >65% win rate)

START WITH STEP 1 NOW.
