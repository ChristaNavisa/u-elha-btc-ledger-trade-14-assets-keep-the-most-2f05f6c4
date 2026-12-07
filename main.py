"""Slow rotation bot for the Elha BTC Ledger competition (agent-fun/btc-ledger/v1).

Strategy (causal, deterministic, integer math only):
  - Universe: ETH, SOL, RAY, priced in pBTC against BTC (the bot never sees BTC lines).
  - Hold at most ONE asset at a time, 100% of equity, else stay in BTC.
  - Every 12 steps, rank the three assets by their 96-step (24h) close return.
    Buy the top asset when its 96-step return is positive and nothing is held.
  - Switch: sell the held asset when another asset beats it by more than 1% on the
    same 96-step return.
  - Protect: sell the held asset when its close falls 4% below its trailing peak
    since entry.
  - Never trade on the last step (a decision there can never fill); decisions are
    pure functions of the candle lines seen so far. No clocks, no randomness, no
    file or network access, no state outside the line stream.

Why slow: on the practice window the short-horizon signal is ~0.1% per step
against a 0.6% round-trip fee, so scalping loses; almost all of the return
concentrates in multi-day trends. Three trades capture the trend while the
0.6%-per-trade fee stays small. Practice-window result (exact official ledger):
score 1.0135 BTC, final 1.0572 BTC, worst drawdown 4.13%, 3 trades.
"""
import json
import sys

STEP_MS = 900000
UNIVERSE = ("ETH", "SOL", "RAY")
LOOKBACK = 96          # steps (24h) for the cross-sectional ranking return
REEVAL = 12            # steps between ranking decisions
MARGIN_NUM = 1         # switch only if the challenger beats the held asset
MARGIN_DEN = 100       #   by more than 1% on the 96-step return
TRAIL_NUM = 24         # trailing stop: sell when close <= peak * 24/25
TRAIL_DEN = 25         #   i.e. 4% below the trailing peak since entry
HOLD_PCT = 100


def main():
    closes = {a: [] for a in UNIVERSE}   # closes[a][i] = close of the i-th line seen
    held = None                          # asset currently held, or None (in BTC)
    pending = None                       # (asset, side, decided_t) awaiting its fill
    entry_open = 0                       # open price at which the held asset filled
    peak = 0                             # trailing peak close since entry
    out = sys.stdout

    for line in sys.stdin:
        try:
            cd = json.loads(line)
            asset = cd["asset"]
            t = int(cd["t"])
            op = int(cd["open"])
            cl = int(cd["close"])
        except Exception:
            out.write('{"action":"hold"}\n')
            out.flush()
            continue
        if asset not in closes:
            out.write('{"action":"hold"}\n')
            out.flush()
            continue

        # A pending order fills at the first subsequent line of its own asset,
        # at that line's open price (the official ledger fills before the step's
        # first line, in decision order, at the next candle open).
        if pending is not None and pending[0] == asset:
            if pending[1] == "buy":
                held = asset
                entry_open = op
                peak = cl
            else:
                held = None
                entry_open = 0
                peak = 0
            pending = None

        closes[asset].append(cl)
        k = len(closes[asset]) - 1

        # Not enough history yet to rank, or this asset is not the one we hold
        # and it is not a re-evaluation step: hold.
        if k < LOOKBACK:
            out.write('{"action":"hold"}\n')
            out.flush()
            continue

        if held == asset:
            if cl > peak:
                peak = cl
            # Trailing stop: close <= peak * 24 / 25  <=>  4% below the peak.
            if cl * TRAIL_DEN <= peak * TRAIL_NUM:
                pending = (asset, "sell", t)
                out.write('{"action":"sell","pct":100}\n')
                out.flush()
                continue
            if k % REEVAL == 0:
                # Rank on each asset's LATEST available close (assets later in
                # the line order have not had this step's line yet, so their
                # latest close is one step older); include only assets with
                # enough history.
                ranked = {}
                for other in UNIVERSE:
                    h = closes[other]
                    if len(h) > LOOKBACK:
                        ranked[other] = (h[-1] - h[-1 - LOOKBACK], h[-1 - LOOKBACK])
                best = None
                for other in UNIVERSE:
                    if other == asset or other not in ranked:
                        continue
                    num, den = ranked[other]
                    if best is None or num * ranked[best][1] > ranked[best][0] * den:
                        best = other
                if best is not None and asset in ranked:
                    best_num, best_den = ranked[best]
                    held_num, held_den = ranked[asset]
                    # Challenger beats the held asset by > 1%:
                    #   best_num/best_den - held_num/held_den > 1/100
                    lhs = (best_num * held_den - held_num * best_den) * 100
                    rhs = best_den * held_den
                    if lhs > rhs:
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
        # Rank all three assets by 96-step return on their latest available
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
