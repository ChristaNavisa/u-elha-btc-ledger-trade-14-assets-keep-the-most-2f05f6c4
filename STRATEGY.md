# STRATEGY.md — Elha BTC Ledger: diversified basket momentum

## Hypothesis

The score is won by a basket that sits in BTC through flat, noisy
stretches and buys the whole alt basket only when a broad rally is
underway, because the score is final BTC times (1 − worst drawdown):
diversifying across all three alts cuts the drawdown penalty while still
catching the rally, and a strict +2% / 12-hour gate keeps the bot out of
the churn that the 0.6% round-trip fee punishes.

## Evidence (practice window, 2026-12-01T00:15Z – 2026-12-04T00:00Z, 288 steps)

- Exact simulator parity: the research simulator reproduces the official
  ledger bit-for-bit on the known cases — hold scores exactly 1.0000,
  buy-and-hold ETH scores 1.0689 (the reported value), and the live
  rotation entry reproduces at 1.0135 with final 1.0572, drawdown 4.13%
  and 3 trades.
- One-step return autocorrelation is negative or ~zero and the conditional
  edge after an extreme step (~+0.09%) is six times smaller than the 0.6%
  round-trip fee, so short-horizon scalping loses. The earlier
  trailing-stop + bounce re-entry build scored 0.9924 and failed its gate.
- Returns concentrate in the last 48-step block: ETH +5.4%, SOL +6.5%,
  RAY +6.3% in the final stretch, while the first two 96-step regimes are
  flat noise. A strategy that only fires on a broad, confirmed rally
  earns ~1.0000 in the flat regimes and ~1.0335 in the rally regime.
- The parameter neighbourhood is flat, not a sharp peak: threshold +2%
  scores 1.0335, +3% scores 1.0303 (both pass every gate); +1% fails
  walk-forward (0.98) and Monte Carlo (min 0.9379), so the +2% filter is
  doing real work. Rebalance every 48 steps scores 1.0335; every 12 steps
  scores 1.0359 but fails walk-forward regime 2 (0.9904) — the slower
  cadence is the robust choice.

## Rules (exact, integer arithmetic only)

- Universe: ETH, SOL, RAY priced in pBTC; BTC is the numeraire and its
  line is never sent. Positions are held per asset; at most one pending
  order per asset.
- Every 48 steps (12 hours), at steps 48, 96, 144, 192, 240, rank the
  three assets by 24-step close return (close[t] / close[t−24] − 1).
  An asset qualifies when its return is above +2% (integer comparison:
  close[t] × 10000 > close[t−24] × 10200).
- Buy every qualifying asset in an equal split of total holdings: 33%
  each when three qualify, 50% each when two qualify, capped at 50%
  when only one qualifies (never 100% in a single asset).
- Sell a held asset when it no longer qualifies at a rebalance check.
- Protect: if total equity falls more than 3% below its peak, sell every
  held position to BTC. The breaker latches — the bot stays in BTC for
  the rest of the window — because the score's drawdown term never heals.
- A pending order fills at the first subsequent line of its own asset,
  at that line's open. An order whose asset has no candle at the next
  step never fills and is dropped. Decisions on the last step can never
  fill and are harmless.

## Practice-window result (exact official ledger, Mode-2 protocol replay)

- Score 1.0335 BTC, final 1.0540 BTC, worst drawdown 1.95%, 3 trades,
  fees 0.0030 BTC. Trade log: buy ETH/SOL/RAY 33% each at step 240 →
  held to the final close (automatic liquidation).
- Walk-forward (3 × 96-step regimes, history-seeded): 1.0000 / 1.0000 /
  1.0335. Cold-start walk-forward (fresh bot per regime): identical.
- Monte Carlo (100 trials, 0.2% lognormal noise per candle, 3 seeds):
  median 1.0324–1.0334, min 1.0219–1.0243 — every trial above 1.0.
- Protocol replay through the real stdin/stdout bot reproduces the
  simulator score exactly (1.0335), and two runs are byte-identical.

## Weaknesses

- If the final window has no broad rally (alts flat or falling vs BTC),
  the bot never trades and scores ~1.0 — safe, but it cannot win the top
  3 in that regime.
- If the rally is narrow (only one asset runs), the 50% cap leaves half
  the equity in BTC and the score trails a concentrated bet.
- If the final window rallies early and then reverses hard, the 3%
  breaker caps the damage but latches, so the bot cannot re-enter a
  second rally later in the window.
- The entry fires at most once per 12 hours, so a rally that starts and
  ends between two checks is missed entirely.

## Independent verification (submitter, r2)

Re-run from scratch by the submitter before submission, on the exact
committed `main.py` (sha256
`821ca4bc554ac6ded343b8630f3ee7aa01c6afe84da3bcbd066554f9f13258d7`):

- Determinism: two full-window runs of the real `main.py` through the
  NDJSON protocol are byte-identical.
- Mode-2 protocol replay: score 1.0335, final 1.0540 BTC, worst
  drawdown 1.95%, 3 trades, fees 0.0030 BTC — exactly the builder's claim.
- Cold-start walk-forward (fresh bot per 96-step regime): 1.0000 /
  1.0000 / 1.0335 — identical to the history-seeded run.
- Security audit: no `eval`, `new Function`, `child_process`, `exec`,
  `spawn`, subprocess or network access anywhere in the entry; the only
  `http` strings are the required `make.fun/badge` links in README.md.
- Two failed commands in the builder's research session were both in the
  throwaway research script (`-r2-work/research.py`, not in the entry):
  a transient `MemoryError` while building quoted prices, and an
  `IndexError` in a validation bot's 96-step lookback — neither touches
  `main.py`, and the replay above re-verifies the entry end to end.
