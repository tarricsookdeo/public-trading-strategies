# Trading Strategies

A collection of automated trading strategies for Public.com brokerage.

## Strategies

### BTC Momentum (`btc_momentum.py`)

A simple momentum strategy for Bitcoin that buys on dips and sells on rallies.

**How it works:**
- Monitors BTC price
- Buys when price drops below a threshold
- Sells when price hits a target
- Uses market orders for immediate execution

**Usage:**

```bash
# Run once with $100 notional, buy at $70k, sell at $75k
python3 btc_momentum.py --notional 100 --buy 70000 --sell 75000

# Reset strategy state (if you want to start fresh)
python3 btc_momentum.py --reset
```

**Setup as a cron job (runs every 5 minutes):**

```bash
# Edit crontab
crontab -e

# Add this line:
*/5 * * * * cd ~/public-trading-strategies && /usr/bin/python3 btc_momentum.py --notional 100 --buy 70000 --sell 75000 >> strategy.log 2>&1
```

**Environment Variables:**
- `PUBLIC_COM_SECRET` - Your Public.com API secret
- `PUBLIC_COM_ACCOUNT_ID` - Default account ID (optional, defaults to 5LO77775)

**State File:**
The strategy maintains state in `.btc_strategy_state.json` to track whether you're in a position and at what price you entered.

## Requirements

- Python 3.10+
- `publicdotcom-py` SDK
- Public.com brokerage account with API access

## Disclaimer

These strategies are for educational purposes. Trading involves risk. Always test thoroughly before using real money.
