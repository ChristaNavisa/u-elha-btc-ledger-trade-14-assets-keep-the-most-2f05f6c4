# STRATEGY.md — Elha BTC Ledger: slow rotation

## Hypothesis

The final score is won by a slow strategy that sits in BTC while the market is
flat and rotates into the strongest alt versus BTC once a multi-day trend forms,
because the practice window proves short-horizon scalping loses to the 0.6%
round-trip fee while almost all of the return concentrates in the last 48-step
rally.

## Evidence (practice window, 2026-12-01T00:15Z – 2026-12-04T00:00Z, 288 steps)

- Exact simulator parity: the research simulator reproduces the official
  `grade-local` result for the momentum baseline bit-for-bit
  (score 620,892,344,722 pBTC, final 787,967,223,127 pBTC, drawdown 212,032 ppm,
  440 trades).
- One-step return autocorrelation is negative or ~zero (ETH −0.128, SOL −0.162,
  RAY +0.078); the conditional edge after an extreme step is ~+0.09% for
  ETH/SOL — six times smaller than the 0.6% round-trip fee. The open-to-close
  gap after an up or down candle is ~0. Mean-reversion and momentum scalpers
  all score 0.80–1.00; the naive momentum baseline scores 0.6209 with 440
  trades and 23% of starting capital burned in fees.
- Returns concentrate in the last two 48-step blocks: ETH +4.0%/+5.4%,
  SOL +2.7%/+6.5%, RAY +6.4%/+6.3%; the first four blocks are noise around zero.
- Oracle DP (perfect foresight, 100% switching, fees included): max final
  1.4447 BTC, score 1.4361 — the live top-5 tie at 1.4295 with 49–50 trades is
  99.5% of the perfect-foresight optimum, so it cannot be reproduced by any
  causal rule; it is almost certainly a schedule fitted to the practice window
  and will not transfer to the unseen final window (Dec 11–14). The best
  CAUSAL score on the practice window is buy-and-hold ETH at 1.0689, and the
  best robust causal score is this rotation at 1.0135.
- Walk-forward: the rotation earns 0.9977× in the flat first half (it mostly
  stays in BTC, no churn bleed) and 1.0597× in the rally second half. The
  parameter optimum is flat — breakout, 6% trail and 2% margin variants give
  the identical result — so the config is not a sharp overfit.

## Rules (exact, integer arithmetic only)

- Universe: ETH, SOL, RAY priced in pBTC; BTC is the numeraire and its line is
  never sent. At most one asset held at a time, 100% of equity.
- Every 12 steps, rank the three assets by 96-step close return
  (close[k] / close[k−96] − 1). Buy the leader when its return is positive and
  nothing is held.
- Switch: sell the held asset when another asset beats it by more than 1% on
  the same 96-step return (exact cross-multiplied integer comparison).
- Protect: sell when the held asset's close falls 4% below its trailing peak
  close since entry (close × 25 ≤ peak × 24).
- A pending order fills at the first subsequent line of its own asset, at that
  line's open — mirroring the official ledger. Decisions on the last step can
  never fill and are harmless.

## Practice-window result (exact official ledger)

- Score 1.0135 BTC, final 1.0572 BTC, worst drawdown 4.13%, 3 trades,
  fees 0.0120 BTC. Trade log: buy RAY step 120 → sell step 216 (−2.6%),
  buy ETH step 228 → held to the final close (+8.4% on that leg).

## Weaknesses

- If the final window is a BTC rally (alts fall vs BTC), the bot stays in BTC
  and scores ~1.0 — safe, but it cannot win the top 3 in that regime.
- If the final window reverses the practice regime early (alts fall, then the
  bot rotates in late), the trailing stop caps the loss at ~4% per leg.
- The bot cannot beat a practice-fitted schedule on the practice board; its
  edge is only on the unseen final window, where fitted schedules trade blindly
  at fixed steps and pay ~0.6% per switch.
