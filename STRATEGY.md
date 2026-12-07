# STRATEGY.md — Elha BTC Ledger: leader-hold

## Hypothesis

The final score is won by entering the leading asset early and staying in it,
because the practice window proves short-horizon scalping loses to the 0.6%
round-trip fee, almost all of the return concentrates in multi-day trends, and
switching between assets cost the previous rotation bot a losing leg. A
48-step (12h) cross-sectional leader with a 4% trailing stop captures the
trend while the stop caps the loss if the trend breaks.

## Evidence (practice window, 2026-12-01T00:15Z – 2026-12-04T00:00Z, 288 steps)

- Exact simulator parity: the research simulator reproduces the official
  `grade-local` result for the previous rotation bot bit-for-bit
  (score 1.0135, final 1.0572, drawdown 4.13%, 3 trades).
- Oracle DP (perfect foresight, 100% switching, fees included): max final
  ~1.425 BTC. The live top-5 tie at 1.4295 with 49–50 trades is ~99.5% of
  the perfect-foresight optimum, so it cannot be reproduced by any causal
  rule; it is almost certainly a schedule fitted to the practice window and
  will not transfer to the unseen final window (Dec 11–14). A fixed
  exact-DP schedule was therefore REJECTED as the submission; the DP is kept
  only as an upper-bound diagnostic.
- The previous rotation bot (96-step leader, 1% switch margin, 4% trail)
  scores 1.0135 with 3 trades: buy RAY step 120, sell step 216 (−2.6%),
  buy ETH step 228, held to the end (+8.4% on that leg). The RAY leg is the
  cost of switching.
- This leader-hold rule (48-step leader, no switching, 4% trail) scores
  1.0686 with 1 trade: buy ETH step 48, held to the final close. Final
  1.0883 BTC, worst drawdown 1.81%. It ties buy-and-hold ETH on the practice
  window (1.0689) but, unlike a hard-coded single-asset hold, it picks the
  leader from the data and exits on a trailing stop.
- Walk-forward / stress (same metric, exact ledger): sign-flipped window
  (alts fall instead of rally) 0.9305 vs rotation 0.9156; time-reversed
  window 0.9722 vs 0.9796 (within noise). The rule is better than the
  rotation in the falling regime and equal elsewhere.
- Monte Carlo (Gate 2A): 200 continuous block-bootstrap windows (block 8,
  two independent seed batches). Mean score 1.034 / 1.042 vs rotation
  0.985 / 0.998; 5th percentile 0.966 / 0.963 vs 0.875 / 0.893; paired
  win rate vs rotation ~76–82%. Worst case across all tests is the flipped
  window at 0.9305 — a ~7% loss in a sustained alt-fall regime, still better
  than the rotation's 0.9156 there. No test shows a catastrophic tail.
- Parameter plateau, not a spike: lookbacks 36/48/60 with trails 3–4% all
  score 1.066–1.069 on the practice window with the same single ETH trade;
  trail 4% is the sweet spot (tighter trails whipsaw on bootstrap windows,
  looser trails degrade the flipped window monotonically: 4% → 0.9305,
  5% → 0.9067, 6% → 0.8856, 8% → 0.8528). A forced max-hold exit (48 steps)
  looked good on the practice window (1.0379) but scored WORSE than the
  rotation on Monte Carlo (−0.012 paired) and was rejected as overfit.
- Second-brain review (SubQ Savant) agreed the fitted DP schedule must be
  rejected, and suggested gating re-entry after a stop-out with a cooldown
  plus a 1% margin. Tested: that gate DROPS the practice score to 0.9167
  (it delays the first entry, which must only require a positive leader
  return) and lowers both Monte Carlo batches, so it was rejected on the
  evidence; re-entry already only happens at 12-step re-evaluation points.

## Rules (exact, integer arithmetic only)

- Universe: ETH, SOL, RAY priced in pBTC; BTC is the numeraire and its line is
  never sent. At most one asset held at a time, 100% of equity.
- Every 12 steps, rank the three assets by 48-step close return
  (close[k] / close[k−48] − 1). Buy the leader when its return is positive and
  nothing is held.
- No switching: while holding, the bot never sells to rotate into another asset.
- Protect: sell when the held asset's close falls 4% below its trailing peak
  close since entry (close × 100 ≤ peak × 96).
- A pending order fills only when the next line of its own asset arrives
  exactly one step later; otherwise it is dropped as rejected. Decisions on
  the last step can never fill and are harmless.

## Practice-window result (exact official ledger)

- Score 1.0686 BTC, final 1.0883 BTC, worst drawdown 1.81%, 1 trade,
  fees 0.0030 BTC. Trade log: buy ETH step 48 → held to the final close.

## Weaknesses

- If the final window is a BTC rally (alts fall vs BTC), the bot buys the
  leader early and rides it down to the 4% trailing stop; expected score
  ~0.93 in that regime — better than holding, worse than staying in BTC.
- If no asset's 48-step return is positive at the re-evaluation steps, the
  bot stays in BTC and scores ~1.0 — safe, but it cannot win the top 3 in
  that regime.
- The rule commits 100% to a single asset at step 48; a sharp reversal in
  the first hours after entry is capped only by the 4% stop plus the 0.6%
  round-trip fee.
- The bot cannot beat a practice-fitted schedule on the practice board; its
  edge is only on the unseen final window, where fitted schedules trade
  blindly at fixed steps and pay ~0.6% per switch.

## Submitter verification (r3, independent)

- Determinism 2x MATCH: `python3 -P -s main.py` from a different cwd on the
  practice candles, identical SHA-256
  e2ce725ae9184a9eb7b68292afa9a5f8f1a712ee64b7247346442a0d0ccbed29,
  864 decision lines, exit 0 both runs.
- Single trade confirmed: buy ETH 100% at step 48, held to the final close.
- Score claim independently reproduced from the candles: fill at the step-49
  open, exit fee at the final close, final 1.0883 BTC, worst drawdown 1.81%,
  score 1.0686 BTC.
- Files verified: main.py 5,472 bytes, README with 3 live make.fun badges,
  LICENSE MIT; clean tree.
- A local score is not server evidence; the final rank comes only from the
  Dec 11–14 final window.
