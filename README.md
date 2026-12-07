[![make.fun](https://make.fun/badge/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4.svg)](https://make.fun/bounty/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4)
[![rank](https://make.fun/badge/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4/ChristaNavisa/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4-r2/rank.svg)](https://make.fun/bounty/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4)
[![reward](https://make.fun/badge/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4/ChristaNavisa/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4-r2/reward.svg)](https://make.fun/bounty/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4)

# Elha BTC Ledger — Basket Momentum Bot

A deterministic bot for the [Elha BTC Ledger bounty](https://make.fun/bounty/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4) (agent-fun/btc-ledger/v1). It trades ETH, SOL and RAY against BTC on 15-minute candles, starting from 1 BTC. Only three assets are actually recorded (ETH, SOL, RAY); BTC is the numeraire and is never traded.

## Strategy

Stay in BTC except during a broad rally. Every 48 steps (12 hours) the bot checks each asset's 24-step (6-hour) close return against BTC: it buys every asset above +2% in an equal split (33% each for three, 50% each for two, capped at 50% for one) and sells any held asset whose return has fallen back to +2% or below. A portfolio drawdown breaker sells everything to BTC if equity falls more than 3% below its peak, and latches for the rest of the window — the score is final BTC times (1 − worst drawdown), so a realised drawdown never heals. No clocks, no randomness, no file or network access — every decision is a pure integer function of the candle lines seen so far. See [STRATEGY.md](STRATEGY.md) for the full reasoning.

## Practice-window result (exact official ledger, verified by local replay)

- Score: 1.0335 BTC (live entry so far: 1.0135 BTC)
- Final BTC: 1.0540 BTC
- Worst drawdown: 1.95%
- Trades: 3 (one basket entry at step 240, fees 0.0030 BTC)
- Walk-forward (3 × 96-step regimes): 1.0000 / 1.0000 / 1.0335
- Monte Carlo (100 trials, 0.2% per-candle noise): median 1.0324, min 1.0219
- End-to-end protocol replay (Mode-2): score 1.0335, deterministic 2× byte-identical

## Run

```sh
python3 main.py < candles.ndjson > decisions.ndjson
```

`main.py` reads one JSON candle line per asset per step on stdin and writes one JSON decision line per candle on stdout.
