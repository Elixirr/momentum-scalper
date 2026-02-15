#!/usr/bin/env python3
"""
Step 2: Market Finder (Updated)
Finds active Polymarket BTC markets using multiple APIs
"""

import requests
import time
from datetime import datetime

GAMMA_API = "https://gamma-api.polymarket.com"
CLOB_API = "https://clob.polymarket.com"


def get_markets_from_gamma():
    """Get markets from Gamma API"""
    try:
        resp = requests.get(f"{GAMMA_API}/markets", params={"limit": 100, "closed": False}, timeout=10)
        if resp.status_code == 200:
            return resp.json()
    except Exception as e:
        print(f"Gamma error: {e}")
    return []


def get_markets_from_clob():
    """Get markets from CLOB API"""
    try:
        resp = requests.get(f"{CLOB_API}/markets", params={"limit": 100, "active": True}, timeout=10)
        if resp.status_code == 200:
            data = resp.json()
            return data.get('data', [])
    except Exception as e:
        print(f"CLOB error: {e}")
    return []


def find_btc_updown_markets():
    """Find active BTC Up/Down markets"""
    all_markets = []
    
    # Try Gamma
    gamma_markets = get_markets_from_gamma()
    all_markets.extend(gamma_markets)
    
    # Try CLOB
    clob_markets = get_markets_from_clob()
    all_markets.extend(clob_markets)
    
    # Filter for BTC Up/Down
    btc_markets = []
    seen_slugs = set()
    
    for m in all_markets:
        slug = m.get('slug', '')
        
        # Skip duplicates
        if slug in seen_slugs:
            continue
        seen_slugs.add(slug)
        
        # Look for BTC Up/Down markets
        question = m.get('question', '')
        
        is_btc = (
            'btc' in slug.lower() or
            'bitcoin' in slug.lower() or
            'btc' in question.lower()
        )
        
        is_updown = (
            'up or down' in question.lower() or
            'up/down' in question.lower()
        )
        
        if is_btc and is_updown:
            btc_markets.append({
                'question': question,
                'slug': slug,
                'condition_id': m.get('conditionId') or m.get('condition_id'),
                'end_date': m.get('endDate') or m.get('end_date_iso'),
                'volume': float(m.get('volume', 0)),
                'liquidity': float(m.get('liquidity', 0)),
                'active': m.get('active', True),
                'closed': m.get('closed', False),
            })
    
    return btc_markets


def get_current_price(condition_id, outcome="Yes"):
    """Get current price for a market outcome"""
    try:
        # Try Gamma
        resp = requests.get(f"{GAMMA_API}/markets", params={"conditionId": condition_id}, timeout=5)
        if resp.status_code == 200:
            markets = resp.json()
            if markets:
                tokens = markets[0].get('tokens', [])
                for t in tokens:
                    if t.get('outcome', '').lower() == outcome.lower():
                        return float(t.get('price', 0))
    except:
        pass
    return None


def main():
    print("=" * 60)
    print("STEP 2: Market Finder")
    print("=" * 60)
    print(f"Time: {datetime.now().strftime('%H:%M:%S')}")
    print()
    
    markets = find_btc_updown_markets()
    
    if not markets:
        print("No active BTC Up/Down markets found.")
        print("BTC 15-min markets are created every 15 minutes.")
        print("Try again at :00, :15, :30, or :45 minutes.")
        return
    
    # Sort by liquidity
    markets.sort(key=lambda x: x['liquidity'], reverse=True)
    
    print(f"Found {len(markets)} BTC Up/Down markets:\n")
    
    for i, m in enumerate(markets[:5], 1):
        status = "CLOSED" if m.get('closed') else "ACTIVE"
        print(f"{i}. [{status}] {m['question'][:55]}")
        print(f"   Slug: {m['slug']}")
        print(f"   Liquidity: ${m['liquidity']:,.0f}")
        
        # Get prices
        price_yes = get_current_price(m['condition_id'], "Yes")
        price_no = get_current_price(m['condition_id'], "No")
        
        if price_yes or price_no:
            print(f"   Prices: Yes={price_yes or 'N/A'}, No={price_no or 'N/A'}")
        
        if m.get('end_date'):
            print(f"   Ends: {m['end_date']}")
        print()
    
    # Best market
    active_markets = [m for m in markets if not m.get('closed')]
    if active_markets:
        best = active_markets[0]
        print("=" * 60)
        print("BEST MARKET TO TRADE:")
        print(f"  {best['question']}")
        print(f"  Slug: {best['slug']}")
        print(f"  Condition ID: {best['condition_id']}")
        
        price_yes = get_current_price(best['condition_id'], "Yes")
        price_no = get_current_price(best['condition_id'], "No")
        
        if price_yes and price_no:
            # Check if in sweet spot (20c-65c)
            in_sweet_spot = 0.20 <= price_yes <= 0.65 or 0.20 <= price_no <= 0.65
            print(f"  Yes: {price_yes:.2f}, No: {price_no:.2f}")
            if in_sweet_spot:
                print("  ✅ IN SWEET SPOT (20c-65c)")
            else:
                print("  ⚠️ Outside sweet spot")
        
        print("=" * 60)
    else:
        print("No active markets available right now.")


if __name__ == "__main__":
    main()
