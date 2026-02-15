#!/usr/bin/env python3
"""
Step 3: Position Manager
Manages entries, exits, and P&L tracking
"""

import csv
import os
from datetime import datetime
from pathlib import Path

# Config
BANKROLL = 14.0  # Starting USDC
POSITION_SIZE = 0.25  # 25% of bankroll per trade
MAX_POSITIONS = 2
MAX_TRADES_PER_DAY = 30
DAILY_LOSS_LIMIT = 5.0
COOLDOWN = 30  # seconds between signals

# File
TRADES_FILE = Path("trades.csv")


class Position:
    def __init__(self, direction, entry_price, size, market_slug, condition_id):
        self.direction = direction  # 'UP' or 'DOWN'
        self.entry_price = entry_price
        self.size = size
        self.market_slug = market_slug
        self.condition_id = condition_id
        self.entry_time = datetime.now()
        self.exit_price = None
        self.exit_time = None
        self.pnl = None
    
    def close(self, exit_price):
        self.exit_price = exit_price
        self.exit_time = datetime.now()
        
        if self.direction == 'UP':
            self.pnl = (exit_price - self.entry_price) * self.size
        else:  # DOWN
            self.pnl = (self.entry_price - exit_price) * self.size
        
        return self.pnl
    
    def to_dict(self):
        return {
            'entry_time': self.entry_time.isoformat(),
            'direction': self.direction,
            'entry_price': self.entry_price,
            'size': self.size,
            'market_slug': self.market_slug,
            'condition_id': self.condition_id,
            'exit_time': self.exit_time.isoformat() if self.exit_time else '',
            'exit_price': self.exit_price or '',
            'pnl': self.pnl if self.pnl else '',
        }


class PositionManager:
    def __init__(self):
        self.bankroll = BANKROLL
        self.positions = []
        self.trades_today = 0
        self.daily_loss = 0.0
        self.last_signal_time = 0
        self.trades = []  # All closed trades
        
        # Load existing trades
        self.load_trades()
    
    def load_trades(self):
        """Load trades from CSV"""
        if not TRADES_FILE.exists():
            return
        
        with open(TRADES_FILE, 'r') as f:
            reader = csv.DictReader(f)
            for row in reader:
                self.trades.append(row)
        
        # Count today's trades
        today = datetime.now().date()
        for t in self.trades:
            try:
                trade_date = datetime.fromisoformat(t['entry_time']).date()
                if trade_date == today:
                    self.trades_today += 1
            except:
                pass
    
    def save_trade(self, position):
        """Save closed trade to CSV"""
        row = position.to_dict()
        
        file_exists = TRADES_FILE.exists()
        
        with open(TRADES_FILE, 'a', newline='') as f:
            writer = csv.DictWriter(f, fieldnames=row.keys())
            if not file_exists:
                writer.writeheader()
            writer.writerow(row)
    
    def can_trade(self):
        """Check if we can enter a new trade"""
        # Check daily limit
        if self.trades_today >= MAX_TRADES_PER_DAY:
            print("❌ Max trades per day reached")
            return False
        
        # Check daily loss limit
        if self.daily_loss <= -DAILY_LOSS_LIMIT:
            print("❌ Daily loss limit hit")
            return False
        
        # Check position limit
        if len(self.positions) >= MAX_POSITIONS:
            print("❌ Max positions reached")
            return False
        
        # Check cooldown
        import time
        if time.time() - self.last_signal_time < COOLDOWN:
            print(f"⏳ Cooldown active")
            return False
        
        return True
    
    def open_position(self, direction, entry_price, market_slug, condition_id, current_price=None):
        """Open a new position"""
        if not self.can_trade():
            return None
        
        # Calculate size (25% of bankroll)
        size_usd = self.bankroll * POSITION_SIZE
        size = size_usd / entry_price if entry_price > 0 else 0
        
        position = Position(direction, entry_price, size, market_slug, condition_id)
        self.positions.append(position)
        
        print(f"\n✅ OPENED: {direction}")
        print(f"   Entry: ${entry_price:.4f}")
        print(f"   Size: {size:.2f} tokens (${size_usd:.2f})")
        print(f"   Bankroll: ${self.bankroll:.2f}")
        
        self.trades_today += 1
        import time
        self.last_signal_time = time.time()
        
        return position
    
    def check_exits(self, current_price, market_price_yes, market_price_no):
        """Check if any positions should be exited"""
        closed = []
        
        for position in self.positions[:]:  # Copy list
            # Determine exit price based on direction
            exit_price = market_price_yes if position.direction == 'UP' else market_price_no
            
            if exit_price is None:
                continue
            
            # Check exit conditions
            should_exit = False
            reason = ""
            
            # Take profit: price >= 80c
            if exit_price >= 0.80:
                should_exit = True
                reason = "Take profit (80c+)"
            
            # Stop loss: price <= 12c
            elif exit_price <= 0.12:
                should_exit = True
                reason = "Stop loss (<12c)"
            
            # Time limit: 10 minutes
            elif (datetime.now() - position.entry_time).total_seconds() > 600:
                should_exit = True
                reason = "Time limit (10min)"
            
            if should_exit:
                pnl = position.close(exit_price)
                self.positions.remove(position)
                self.bankroll += pnl
                self.daily_loss += pnl
                
                self.save_trade(position)
                
                win = "✅" if pnl > 0 else "❌"
                print(f"\n{win} CLOSED: {position.direction}")
                print(f"   Exit: ${exit_price:.4f}")
                print(f"   P&L: ${pnl:+.2f}")
                print(f"   Reason: {reason}")
                print(f"   Bankroll: ${self.bankroll:.2f}")
                
                closed.append(position)
        
        return closed
    
    def get_status(self):
        """Get current status"""
        return {
            'bankroll': self.bankroll,
            'open_positions': len(self.positions),
            'trades_today': self.trades_today,
            'daily_loss': self.daily_loss,
        }
    
    def print_summary(self):
        """Print trading summary"""
        total_pnl = sum(float(t['pnl']) for t in self.trades if t.get('pnl'))
        wins = sum(1 for t in self.trades if float(t.get('pnl', 0)) > 0)
        losses = sum(1 for t in self.trades if float(t.get('pnl', 0)) < 0)
        
        print("\n" + "=" * 50)
        print("POSITION MANAGER SUMMARY")
        print("=" * 50)
        print(f"Bankroll: ${self.bankroll:.2f}")
        print(f"Open Positions: {len(self.positions)}")
        print(f"Trades Today: {self.trades_today}")
        print(f"Daily P&L: ${self.daily_loss:.2f}")
        print(f"\nTotal Trades: {len(self.trades)}")
        print(f"Wins: {wins}, Losses: {losses}")
        if wins + losses > 0:
            print(f"Win Rate: {wins/(wins+losses)*100:.1f}%")
        print(f"Total P&L: ${total_pnl:.2f}")
        print("=" * 50)


def main():
    # Demo
    pm = PositionManager()
    
    # Simulate some trades
    print("Testing Position Manager...")
    
    # Open a position
    pm.open_position('UP', 0.45, 'btc-updown-test', '0xtest')
    
    # Check exits with various prices
    pm.check_exits(69000, 0.82, 0.18)  # Take profit
    pm.check_exits(69000, 0.10, 0.90)  # Stop loss
    pm.check_exits(69000, 0.50, 0.50)  # No exit
    
    pm.print_summary()


if __name__ == "__main__":
    main()
