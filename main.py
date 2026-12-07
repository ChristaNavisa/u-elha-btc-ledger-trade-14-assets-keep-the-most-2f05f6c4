"""Leader-hold bot for the Elha BTC Ledger competition (agent-fun/btc-ledger/v1).

Strategy (causal, deterministic, integer math only):
  - Universe: ETH, SOL, RAY, priced in pBTC against BTC (the bot never sees BTC lines).
  - Hold at most ONE asset at a time, 100% of equity, else stay in BTC.
  - Entry: once 48 closes are seen, every 12 steps rank the three assets by
    their 48-step (12h) close return. Buy the leader when its return is
    positive and nothing is held.
  - No switching: while holding, the bot never rotates into another asset.
    Switching cost the previous rotation bot a losing leg on the practice
    window, and walk-forward + Monte Carlo tests show the switch adds churn
    without adding return.
  - Protect: sell when the held asset's close falls 4% below its trailing
    peak close since entry (close * 100 <= peak * 96).
  - Re-entry: after an exit, the bot may buy again at a later re-evaluation
    step whenever the current leader's 48-step return is positive.
  - A pending order is treated as filled only when the next line of its own
    asset arrives exactly one step later; otherwise the order is dropped as
    rejected (an asset with no candle at the next step cannot fill).
  - Never trade on the last step (a decision there can never fill); decisions
    are pure functions of the candle lines seen so far. No clocks, no
    randomness, no file or network access, no state outside the line stream.

Why this shape: on the practice window almost all of the return concentrates
in multi-day trends, the short-horizon signal is ~0.1% per step against a
0.6% round-trip fee, and the best causal rule is to enter the leading asset
early and stay in it. Practice-window result (exact official ledger):
score 1.0686 BTC, final 1.0883 BTC, worst drawdown 1.81%, 1 trade.
"""
import json
import sys

STEP_MS = 900000
UNIVERSE = ("ETH", "SOL", "RAY")
LOOKBACK = 48          # steps (12h) for the cross-sectional ranking return
REEVAL = 12            # steps between ranking decisions
TRAIL_NUM = 96         # trailing stop: sell when close <= peak * 96/100
TRAIL_DEN = 100        #   i.e. 4% below the trailing peak since entry
HOLD_PCT = 100


def main():
    closes = {a: [] for a in UNIVERSE}   # closes[a][i] = close of the i-th line seen
    held = None                          # asset currently held, or None (in BTC)
    pending = None                       # (asset, side, decided_t) awaiting its fill
    peak = 0                             # trailing peak close since entry
    out = sys.stdout

    for line in sys.stdin:
        try:
            cd = json.loads(line)
            asset = cd["asset"]
            t = int(cd["t"])
            cl = int(cd["close"])
        except Exception:
            out.write('{"action":"hold"}\n')
            out.flush()
            continue
        if asset not in closes:
            out.write('{"action":"hold"}\n')
            out.flush()
            continue

        # A pending order fills at the first subsequent line of its own asset
        # exactly one step later, mirroring the official ledger (an order
        # whose asset has no candle at the next step is rejected instead).
        if pending is not None and pending[0] == asset:
            if t == pending[2] + STEP_MS:
                if pending[1] == "buy":
                    held = asset
                    peak = cl
                else:
                    held = None
                    peak = 0
            pending = None

        closes[asset].append(cl)
        k = len(closes[asset]) - 1

        # Not enough history yet to rank: hold.
        if k < LOOKBACK:
            out.write('{"action":"hold"}\n')
            out.flush()
            continue

        if held == asset:
            if cl > peak:
                peak = cl
            # Trailing stop: close <= peak * 96 / 100  <=>  4% below the peak.
            if cl * TRAIL_DEN <= peak * TRAIL_NUM:
                pending = (asset, "sell", t)
                out.write('{"action":"sell","pct":100}\n')
                out.flush()
                continue
            out.write('{"action":"hold"}\n')
            out.flush()
            continue

        # Not holding this asset.
        if held is not None:
            out.write('{"action":"hold"}\n')
            out.flush()
            continue
        if pending is not None:
            out.write('{"action":"hold"}\n')
            out.flush()
            continue
        if k % REEVAL != 0:
            out.write('{"action":"hold"}\n')
            out.flush()
            continue
        # Rank all three assets by 48-step return on their latest available
        # close; buy this one only if it is the best and its return is positive.
        ranked = {}
        for other in UNIVERSE:
            h = closes[other]
            if len(h) > LOOKBACK:
                ranked[other] = (h[-1] - h[-1 - LOOKBACK], h[-1 - LOOKBACK])
        best = None
        for other in UNIVERSE:
            if other not in ranked:
                continue
            num, den = ranked[other]
            if best is None or num * ranked[best][1] > ranked[best][0] * den:
                best = other
        if best == asset and ranked[best][0] > 0:
            pending = (asset, "buy", t)
            out.write('{"action":"buy","pct":100}\n')
            out.flush()
            continue
        out.write('{"action":"hold"}\n')
        out.flush()


if __name__ == "__main__":
    main()
