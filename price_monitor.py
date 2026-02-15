#!/usr/bin/env python3
"""
Step 1: Price Monitor
Polls Binance BTC price every 3 seconds and detects momentum signals.

Signal: BTC moves 0.2%+ in one direction within 45 seconds
"""

import time
import requests
from collections import deque
from datetime import datetime

# Config
BINANCE_API = "https://api.binance.com/api/v3/ticker/price?symbol=BTCUSDT"
POLL_INTERVAL = 3  # seconds
MOMENTUM_WINDOW = 45  # seconds
MOMENTUM_THRESHOLD = 0.002  # 0.2%

# Price history (circular buffer for last 45 seconds)
price_history = deque(maxlen=15)  # 15 * 3s = 45s

last_price = None
last_direction = None
signal_cooldown = 0


def get_binance_price():
    """Fetch BTC price from Binance"""
    try:
        resp = requests.get(BINANCE_API, timeout=5)
        if resp.status_code == 200:
            return float(resp.json()['price'])
    except Exception as e:
        print(f"Error fetching price: {e}")
    return None


def detect_momentum():
    """Detect if price moved 0.2%+ in one direction within 45 seconds"""
    global last_direction, signal_cooldown
    
    if len(price_history) < 3:
        return None
    
    # Check cooldown
    if signal_cooldown > 0:
        signal_cooldown -= POLL_INTERVAL
        return None
    
    # Get oldest and newest prices in window
    oldest = price_history[0]['price']
    newest = price_history[-1]['price']
    
    change_pct = (newest - oldest) / oldest
    
    # Up signal
    if change_pct > MOMENTUM_THRESHOLD:
        if last_direction != 'UP':
            last_direction = 'UP'
            signal_cooldown = 30  # 30 second cooldown
            return {
                'direction': 'UP',
                'change_pct': change_pct,
                'entry_price': newest,
                'time': datetime.now().isoformat()
            }
    
    # Down signal
    elif change_pct < -MOMENTUM_THRESHOLD:
        if last_direction != 'DOWN':
            last_direction = 'DOWN'
            signal_cooldown = 30
            return {
                'direction': 'DOWN',
                'change_pct': change_pct,
                'entry_price': newest,
                'time': datetime.now().isoformat()
            }
    
    # Reset direction if price returns to baseline
    if abs(change_pct) < 0.001:
        last_direction = None
    
    return None


def main():
    global last_price
    
    print("=" * 50)
    print("STEP 1: Price Monitor")
    print("=" * 50)
    print(f"Poll interval: {POLL_INTERVAL}s")
    print(f"Momentum window: {MOMENTUM_WINDOW}s")
    print(f"Momentum threshold: {MOMENTUM_THRESHOLD*100}%")
    print("=" * 50)
    
    while True:
        price = get_binance_price()
        
        if price:
            timestamp = time.time()
            price_history.append({'price': price, 'time': timestamp})
            
            if last_price:
                change = ((price - last_price) / last_price) * 100
                direction = "↑" if price > last_price else "↓" if price < last_price else "-"
                print(f"[{datetime.now().strftime('%H:%M:%S')}] ${price:,.2f} {direction} {change:+.2f}%")
            
            last_price = price
            
            # Check for momentum signal
            signal = detect_momentum()
            if signal:
                print("\n" + "=" * 50)
                print(f"🚨 MOMENTUM SIGNAL: {signal['direction']}")
                print(f"   Change: {signal['change_pct']*100:+.2f}%")
                print(f"   Price: ${signal['entry_price']:,.2f}")
                print(f"   Time: {signal['time']}")
                print("=" * 50 + "\n")
        
        time.sleep(POLL_INTERVAL)


if __name__ == "__main__":
    main()
