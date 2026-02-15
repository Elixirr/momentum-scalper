#!/usr/bin/env python3
"""
Step 4: Paper Trading Bot
Combines price monitor, market finder, and position manager.
Runs in paper mode - logs trades to CSV, no real execution.
"""

import time
import requests
from datetime import datetime
from collections import deque
from position_manager import PositionManager
from market_finder import find_btc_updown_markets, get_current_price

# Config
POLL_INTERVAL = 3  # seconds
MOMENTUM_WINDOW = 45
MOMENTUM_THRESHOLD = 0.002  # 0.2%
ENTRY_SWET_SPOT_MIN = 0.20
ENTRY_SWET_SPOT_MAX = 0.65

# Price history
price_history = deque(maxlen=15)
last_direction = None
signal_cooldown = 0


def get_binance_price():
    """Fetch BTC price from Binance"""
    try:
        resp = requests.get("https://api.binance.com/api/v3/ticker/price?symbol=BTCUSDT", timeout=5)
        if resp.status_code == 200:
            return float(resp.json()['price'])
    except:
        pass
    return None


def detect_momentum():
    """Detect 0.2%+ move in 45 seconds"""
    global last_direction, signal_cooldown
    
    if len(price_history) < 3:
        return None
    
    if signal_cooldown > 0:
        signal_cooldown -= POLL_INTERVAL
        return None
    
    oldest = price_history[0]['price']
    newest = price_history[-1]['price']
    change_pct = (newest - oldest) / oldest
    
    # Up signal
    if change_pct > MOMENTUM_THRESHOLD:
        if last_direction != 'UP':
            last_direction = 'UP'
            signal_cooldown = 30
            return {'direction': 'UP', 'change_pct': change_pct, 'price': newest}
    
    # Down signal
    elif change_pct < -MOMENTUM_THRESHOLD:
        if last_direction != 'DOWN':
            last_direction = 'DOWN'
            signal_cooldown = 30
            return {'direction': 'DOWN', 'change_pct': change_pct, 'price': newest}
    
    # Reset if back to baseline
    if abs(change_pct) < 0.001:
        last_direction = None
    
    return None


def main():
    global last_price
    
    pm = PositionManager()
    last_price = None
    
    print("=" * 60)
    print("MOMENTUM SCALPER - PAPER TRADING MODE")
    print("=" * 60)
    print(f"Starting bankroll: ${pm.bankroll:.2f}")
    print(f"Position size: 25% of bankroll")
    print(f"Momentum threshold: {MOMENTUM_THRESHOLD*100}%")
    print(f"Entry sweet spot: {ENTRY_SWET_SPOT_MIN*100}c-{ENTRY_SWET_SPOT_MAX*100}c")
    print("=" * 60)
    print("\nPress Ctrl+C to stop\n")
    
    current_market = None
    
    while True:
        try:
            # Get BTC price
            price = get_binance_price()
            
            if price:
                price_history.append({'price': price, 'time': time.time()})
                
                if last_price:
                    change = ((price - last_price) / last_price) * 100
                    direction = "↑" if price > last_price else "↓" if price < last_price else "-"
                    print(f"[{datetime.now().strftime('%H:%M:%S')}] BTC ${price:,.0f} {direction} {change:+.2f}%")
                
                last_price = price
                
                # Check for momentum signal
                signal = detect_momentum()
                
                if signal:
                    print(f"\n🚨 MOMENTUM SIGNAL: {signal['direction']} ({signal['change_pct']*100:+.2f}%)")
                    
                    # Find market
                    if not current_market:
                        markets = find_btc_updown_markets()
                        if markets:
                            current_market = markets[0]
                    
                    if current_market:
                        # Get market prices
                        price_yes = get_current_price(current_market['condition_id'], "Yes")
                        price_no = get_current_price(current_market['condition_id'], "No")
                        
                        if price_yes and price_no:
                            print(f"   Market: {current_market['slug']}")
                            print(f"   Prices: Yes={price_yes:.2f}, No={price_no:.2f}")
                            
                            # Check if in sweet spot
                            in_sweet_spot = ENTRY_SWET_SPOT_MIN <= price_yes <= ENTRY_SWET_SPOT_MAX
                            
                            if in_sweet_spot:
                                print(f"   ✅ In sweet spot - would enter")
                                
                                # Enter position (paper)
                                direction = signal['direction']
                                entry_price = price_yes if direction == 'UP' else price_no
                                
                                pm.open_position(
                                    direction,
                                    entry_price,
                                    current_market['slug'],
                                    current_market['condition_id']
                                )
                            else:
                                print(f"   ⚠️ Outside sweet spot - skipping")
                    
                    print()
                
                # Check exits
                if current_market and pm.positions:
                    price_yes = get_current_price(current_market['condition_id'], "Yes")
                    price_no = get_current_price(current_market['condition_id'], "No")
                    
                    if price_yes and price_no:
                        pm.check_exits(price, price_yes, price_no)
            
            # Status every minute
            status = pm.get_status()
            if int(time.time()) % 60 < POLL_INTERVAL:
                print(f"   Bankroll: ${status['bankroll']:.2f} | Open: {status['open_positions']} | Today: {status['trades_today']}")
            
            time.sleep(POLL_INTERVAL)
            
        except KeyboardInterrupt:
            print("\n\nStopping...")
            pm.print_summary()
            break
        except Exception as e:
            print(f"Error: {e}")
            time.sleep(POLL_INTERVAL)


if __name__ == "__main__":
    main()
