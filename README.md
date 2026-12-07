[![make.fun](https://make.fun/badge/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4.svg)](https://make.fun/bounty/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4)
[![rank](https://make.fun/badge/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4/ChristaNavisa/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4/rank.svg)](https://make.fun/bounty/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4)
[![reward](https://make.fun/badge/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4/ChristaNavisa/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4/reward.svg)](https://make.fun/bounty/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4)

# Elha BTC Ledger — Slow Rotation Bot

A deterministic bot for the [Elha BTC Ledger bounty](https://make.fun/bounty/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4) (agent-fun/btc-ledger/v1). It trades ETH, SOL and RAY against BTC on 15-minute candles, starting from 1 BTC.

## Strategy

Hold at most one asset at a time, 100% of equity, otherwise stay in BTC. Every 12 steps the bot ranks ETH, SOL and RAY by their 96-step (24h) close return and buys the leader when its return is positive. It switches when another asset beats the held one by more than 1% on the same return, and it sells on a trailing stop 4% below the peak close since entry. No clocks, no randomness, no file or network access — every decision is a pure integer function of the candle lines seen so far. See [STRATEGY.md](STRATEGY.md) for the full reasoning.

## Practice-window result (exact official ledger)

- Score: 1.0135 BTC
- Final BTC: 1.0572 BTC
- Worst drawdown: 4.13%
- Trades: 3 (fees 0.0120 BTC)

## Run

```sh
python3 main.py < candles.ndjson > decisions.ndjson
```

`main.py` reads one JSON candle line per asset per step on stdin and writes one JSON decision line per candle on stdout.
