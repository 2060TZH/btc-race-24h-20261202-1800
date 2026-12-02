# BTC Race Bot — btc-race-24h-20261202-1800

[![make.fun](https://make.fun/badge/btc-race-24h-20261202-1800.svg)](https://make.fun/bounty/btc-race-24h-20261202-1800)
[![rank](https://make.fun/badge/btc-race-24h-20261202-1800/2060TZH/btc-race-24h-20261202-1800/rank.svg)](https://make.fun/bounty/btc-race-24h-20261202-1800)
[![reward](https://make.fun/badge/btc-race-24h-20261202-1800/2060TZH/btc-race-24h-20261202-1800/reward.svg)](https://make.fun/bounty/btc-race-24h-20261202-1800)

A trading bot for the [make.fun](https://make.fun) competition
[Race a BTC trading bot live for 24 hours](https://make.fun/bounty/btc-race-24h-20261202-1800):
it trades Coinbase Wrapped BTC (cbBTC) against USDC, minute by minute, on
1-minute on-chain bars from an Orca Whirlpool pool, starting with $1,000 of
paper money. Long only, at most one open position.

## Strategy

Dip-buy, written from scratch: the bot buys a close 0.8% below the highest
close of the last 30 minutes and sells at +1% from its entry price, or at
−1% if the dip keeps dipping. It trades rarely on purpose — a full-size
round trip costs roughly 26 bps in fees, slippage and impact, so only a
move of about 1% is worth catching. On the dev window (a choppy 24 hours
drifting down 1.6%, $60,467 → $59,525) it makes about +$21 on two round
trips while the breakout bot from the previous race and all six house
baselines lose money there; on the previous race's rising dev window the
same parameters still make about +$5. The entry price each trade is judged
against is the position's own cost basis, so it is the price actually paid,
fees included. All arithmetic is integer, all decisions are deterministic.

## Run

```
python3 main.py
```

The bot speaks agent-fun/bars-replay/v1 over NDJSON stdin/stdout (see the
competition kit's `protocol.schema.json`). The kit's Python SDK shim is vendored
unchanged under `vendor/`.
