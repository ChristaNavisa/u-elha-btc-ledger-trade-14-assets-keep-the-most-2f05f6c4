[![make.fun](https://make.fun/badge/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4.svg)](https://make.fun/bounty/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4)
[![rank](https://make.fun/badge/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4/ChristaNavisa/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4/rank.svg)](https://make.fun/bounty/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4)
[![reward](https://make.fun/badge/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4/ChristaNavisa/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4/reward.svg)](https://make.fun/bounty/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4)

# Elha BTC Ledger — Leader-Hold Bot

A deterministic bot for the [Elha BTC Ledger bounty](https://make.fun/bounty/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4) (agent-fun/btc-ledger/v1). It trades ETH, SOL and RAY against BTC on 15-minute candles, starting from 1 BTC.

## Strategy

Hold at most one asset at a time, 100% of equity, otherwise stay in BTC. Every 12 steps the bot ranks ETH, SOL and RAY by their 48-step (12h) close return and buys the leader when its return is positive. It never switches while holding — switching cost the previous rotation bot a losing leg — and it sells on a trailing stop 4% below the peak close since entry. After an exit it may buy again at a later re-evaluation step whenever the current leader's return is positive. No clocks, no randomness, no file or network access — every decision is a pure integer function of the candle lines seen so far. See [STRATEGY.md](STRATEGY.md) for the full reasoning, including why a fixed exact-DP schedule fitted to the practice window was rejected (the final window is unseen).

## Practice-window result (exact official ledger)

- Score: 1.0686 BTC
- Final BTC: 1.0883 BTC
- Worst drawdown: 1.81%
- Trades: 1 (fees 0.0030 BTC)

Previous best version (rotation, r2): score 1.0135, final 1.0572, drawdown 4.13%, 3 trades.

## Run

```sh
python3 main.py < candles.ndjson > decisions.ndjson
```

`main.py` reads one JSON candle line per asset per step on stdin and writes one JSON decision line per candle on stdout.
