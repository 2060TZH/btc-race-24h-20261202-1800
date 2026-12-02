"""Dip-buy BTC trading bot for make.fun btc-race-24h-20261202-1800.

Trades Coinbase Wrapped BTC (cbBTC) against USDC, minute by minute, on
1-minute on-chain bars, starting with $1,000 of paper money. Long only, at
most one open position, full size per trade.

Idea, in one line: buy the dip in a choppy market and take a quick profit,
instead of chasing breakouts that keep failing.

Why this shape: the dev window drifts down about 1.6% over 24 hours with no
clean trend, just chop between roughly $59.5k and $60.9k. On that window a
breakout bot buys every small push up and gets stopped out again and again
(the previous race's breakout bot loses about $28 there, and every house
baseline loses too). But the same chop keeps bouncing: a close 0.8% below the
last half hour's high is usually a local low, and the price recovers about
1% from there often enough to pay the roughly 26 bps a round trip costs.
So the bot waits for that dip, buys it in full, and sells at +1% or at -1%
if the dip keeps dipping. It trades rarely on purpose: two round trips in
the dev window, plus one position still open at the end.

All arithmetic is integer, all decisions are deterministic: no wall clock, no
randomness, no network, no files outside this repository. The entry price a
trade is judged against is the position's own cost basis, read from the
account the harness sends each batch, so it is the price actually paid,
fees included.

Speaks agent-fun/bars-replay/v1 through the kit's Python SDK shim, vendored
unchanged under vendor/.
"""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "vendor"))
import makefun_bars

SYMBOL = "CBBTC"

# Strategy parameters, in basis points (1 bp = 0.01%) and bars.
LOOKBACK_BARS = 30      # dip measured against the highest close of this many bars
DIP_BPS = 80            # enter when the close is this far below that high
TAKE_BPS = 100          # sell when the close is this far above the entry price
STOP_BPS = 100          # sell when the close is this far below the entry price
COOLDOWN_BARS = 5       # bars to wait after an exit before the next entry
LAST_ENTRY_BAR = 1400   # do not open after this many bars seen
MAX_SLIPPAGE_BPS = 100  # reject a fill more than this above/below the latest close


class DipBuy:
    """Keeps the close history and the enter/exit state."""

    def __init__(self):
        self.closes = []          # closes, oldest first, one per CBBTC bar seen
        self.cooldown_until = -1  # bars seen before which no new entry

    def on_batch(self, state, batch):
        for bar in batch.get("bars", []):
            if bar.get("symbol") == SYMBOL:
                self.closes.append(int(bar["c"]))
        if state.warming_up:
            return []
        if len(self.closes) <= LOOKBACK_BARS:
            return []

        close = self.closes[-1]
        bars_seen = len(self.closes)
        holding = state.positions.get(SYMBOL)

        if holding is not None and holding.qty > 0:
            return self._maybe_exit(state, close, bars_seen, holding)
        return self._maybe_enter(state, close, bars_seen)

    def _entry_price(self, state, holding):
        """Average price actually paid per unit, from the cost basis."""
        symbol = state.symbols[SYMBOL]
        quote_scale = state.hello["capital"]["quote_scale"]
        scale = 10 ** (symbol["qty_scale"] + symbol["price_scale"] - quote_scale)
        return holding.cost * scale // holding.qty

    def _maybe_enter(self, state, close, bars_seen):
        if bars_seen > LAST_ENTRY_BAR or bars_seen <= self.cooldown_until:
            return []
        high = max(self.closes[-LOOKBACK_BARS - 1:-1])
        if close * 10000 > high * (10000 - DIP_BPS):
            return []
        return [{
            "side": "buy",
            "symbol": SYMBOL,
            "notional_quote_units": state.cash,
            "max_slippage_bps": MAX_SLIPPAGE_BPS,
        }]

    def _maybe_exit(self, state, close, bars_seen, holding):
        entry = self._entry_price(state, holding)
        took_profit = close * 10000 >= entry * (10000 + TAKE_BPS)
        stopped_out = close * 10000 <= entry * (10000 - STOP_BPS)
        if not (took_profit or stopped_out):
            return []
        self.cooldown_until = bars_seen + COOLDOWN_BARS
        return [{
            "side": "sell",
            "symbol": SYMBOL,
            "qty": holding.qty,
            "max_slippage_bps": MAX_SLIPPAGE_BPS,
        }]


_STRATEGY = DipBuy()


def on_batch(state, batch):
    return _STRATEGY.on_batch(state, batch)


if __name__ == "__main__":
    makefun_bars.run(on_batch)
