#!/usr/bin/env python3
"""
Bitcoin momentum strategy for Public.com
Buys when price drops below threshold, sells when it hits target.
"""

import os
import json
import sys
from datetime import datetime
from pathlib import Path

# Add user site-packages for publicdotcom-py
import site
site.addsitedir(os.path.expanduser("~/.local/lib/python3.13/site-packages"))

from public_api_sdk import PublicApiClient, PublicApiClientConfiguration

# Configuration
STATE_FILE = Path(__file__).parent / ".btc_strategy_state.json"


def load_state():
    """Load strategy state from file."""
    if STATE_FILE.exists():
        with open(STATE_FILE) as f:
            return json.load(f)
    return {"in_position": False, "entry_price": None, "last_check": None}


def save_state(state):
    """Save strategy state to file."""
    with open(STATE_FILE, "w") as f:
        json.dump(state, f, indent=2)


def get_btc_price(client):
    """Get current Bitcoin price from Public.com."""
    try:
        quote = client.quotes.get_quote("BTC", "CRYPTO")
        return float(quote.last_price)
    except Exception as e:
        print(f"Error fetching BTC price: {e}")
        return None


def place_order(client, symbol, side, notional_amount, account_id):
    """Place a market order."""
    try:
        order = client.orders.place_order(
            account_id=account_id,
            symbol=symbol,
            side=side,  # "BUY" or "SELL"
            type="MARKET",
            amount=notional_amount
        )
        return order
    except Exception as e:
        print(f"Error placing {side} order: {e}")
        return None


def run_strategy(notional_amount, buy_price, sell_price, account_id=None):
    """
    Run the Bitcoin momentum strategy.
    
    Args:
        notional_amount: Dollar amount to trade (e.g., 100.00)
        buy_price: Price threshold to buy (e.g., 70000.00)
        sell_price: Price target to sell (e.g., 75000.00)
        account_id: Public.com account ID (defaults to PUBLIC_COM_ACCOUNT_ID env var)
    """
    account_id = account_id or os.environ.get("PUBLIC_COM_ACCOUNT_ID")
    if not account_id:
        raise ValueError("Account ID must be provided via --account-id or PUBLIC_COM_ACCOUNT_ID env var")
    
    # Initialize Public.com client
    config = PublicApiClientConfiguration()
    client = PublicApiClient(config)
    
    # Load current state
    state = load_state()
    
    # Get current BTC price
    current_price = get_btc_price(client)
    if current_price is None:
        print("Failed to get BTC price. Exiting.")
        return
    
    print(f"[{datetime.now()}] BTC Price: ${current_price:,.2f}")
    print(f"  In position: {state['in_position']}")
    print(f"  Entry price: ${state['entry_price']}" if state['entry_price'] else "  Entry price: None")
    print(f"  Buy threshold: ${buy_price:,.2f}")
    print(f"  Sell target: ${sell_price:,.2f}")
    
    action_taken = False
    
    if not state["in_position"]:
        # Not in position - check if we should buy
        if current_price <= buy_price:
            print(f"\n🟢 BUY SIGNAL: Price ${current_price:,.2f} <= ${buy_price:,.2f}")
            
            order = place_order(client, "BTC", "BUY", notional_amount, account_id)
            
            if order:
                print(f"✅ BUY order placed: ${notional_amount} of BTC")
                print(f"   Order ID: {order.id}")
                
                # Update state
                state["in_position"] = True
                state["entry_price"] = current_price
                state["last_check"] = datetime.now().isoformat()
                save_state(state)
                action_taken = True
            else:
                print("❌ Failed to place BUY order")
        else:
            print(f"  No action: Price above buy threshold")
    
    else:
        # In position - check if we should sell
        if current_price >= sell_price:
            print(f"\n🔴 SELL SIGNAL: Price ${current_price:,.2f} >= ${sell_price:,.2f}")
            
            order = place_order(client, "BTC", "SELL", notional_amount, account_id)
            
            if order:
                print(f"✅ SELL order placed: ${notional_amount} of BTC")
                print(f"   Order ID: {order.id}")
                
                # Calculate P&L
                pnl = (current_price - state["entry_price"]) / state["entry_price"] * 100
                print(f"   Approx. P&L: {pnl:+.2f}%")
                
                # Update state
                state["in_position"] = False
                state["entry_price"] = None
                state["last_check"] = datetime.now().isoformat()
                save_state(state)
                action_taken = True
            else:
                print("❌ Failed to place SELL order")
        else:
            print(f"  Holding: Price below sell target")
    
    if not action_taken:
        state["last_check"] = datetime.now().isoformat()
        save_state(state)
    
    print()


def reset_state():
    """Reset strategy state (useful for testing)."""
    if STATE_FILE.exists():
        STATE_FILE.unlink()
        print("Strategy state reset.")
    else:
        print("No state file to reset.")


if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="Bitcoin momentum trading strategy")
    parser.add_argument("--notional", type=float, default=100.0, 
                        help="Dollar amount to trade (default: 100)")
    parser.add_argument("--buy", type=float, required=True,
                        help="Price threshold to buy BTC")
    parser.add_argument("--sell", type=float, required=True,
                        help="Price target to sell BTC")
    parser.add_argument("--account-id", type=str, default=None,
                        help="Public.com account ID")
    parser.add_argument("--reset", action="store_true",
                        help="Reset strategy state")
    
    args = parser.parse_args()
    
    if args.reset:
        reset_state()
        sys.exit(0)
    
    # Validate prices
    if args.sell <= args.buy:
        print("Error: Sell price must be greater than buy price")
        sys.exit(1)
    
    run_strategy(args.notional, args.buy, args.sell, args.account_id)
