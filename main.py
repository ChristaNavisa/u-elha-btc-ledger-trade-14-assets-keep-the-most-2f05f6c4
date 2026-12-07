#!/usr/bin/env python3
"""Elha BTC Ledger bot — diversified basket momentum (r2).

Reads one JSON candle line per asset per step on stdin and writes exactly one
JSON decision per line on stdout, following the agent-fun/btc-ledger/v1
protocol. Pure integer arithmetic, no randomness, no clocks, no file or
network access: every decision is a deterministic function of the candle
lines seen so far.

Strategy (see STRATEGY.md): stay in BTC except when a broad rally is
underway. Every 48 steps (12 hours) the bot checks each asset's 24-step
(6-hour) close return against BTC. It buys every asset whose return is above
+2% in an equal split (33% each for three, 50% each for two, capped 50% for
one) and sells any held asset whose return has dropped back to or below +2%.
A portfolio-level drawdown breaker sells everything to BTC if equity falls
more than 3% below its peak; once tripped it latches and the bot stays in BTC
for the rest of the window, because the score is final BTC times
(1 - worst drawdown) and a realised drawdown never heals.
"""

import json
import sys

ASSETS = ("ETH", "SOL", "RAY")
SCALE = 10 ** 12
FEE_KEEP = 9970  # 0.3% fee: keep 99.7% of the traded value

LOOKBACK = 24       # steps (6 hours) for the momentum return
THRESH_BP = 200     # entry requires a 24-step return above +2%
REBALANCE = 48      # steps (12 hours) between signal checks
DD_BREAK_BP = 300   # portfolio drawdown breaker: 3% below peak equity
SINGLE_CAP = 50     # never put more than 50% of equity in a lone qualifier


class Bot:
    def __init__(self):
        self.hist = {a: [] for a in ASSETS}
        self.last_close = {a: 0 for a in ASSETS}
        self.btc = SCALE
        self.pos = {a: 0 for a in ASSETS}
        # asset -> (kind, amount, step decided); fills at the asset's next line
        self.pending = {}
        self.cur_t = None
        self.step = -1
        self.held = {a: False for a in ASSETS}
        self.peak = SCALE
        self.breaker_on = False

    def equity(self):
        total = self.btc
        for a in ASSETS:
            if self.pos[a]:
                total += self.pos[a] * self.last_close[a] // SCALE
        return total

    def _settle_pending(self, asset, line):
        """Fill (or drop) this asset's pending order at this line's open.

        An order decided on the previous step fills at this step's open. An
        order whose asset had no candle at the next step never fills, so a
        pending order still unsettled two steps later is dropped.
        """
        order = self.pending.pop(asset, None)
        if order is None:
            return
        kind, amount, decided_step = order
        if self.step - decided_step >= 2:
            return
        op = line["open"]
        if kind == "buy":
            if amount > self.btc:
                return
            qty = (amount * FEE_KEEP // 10000) * SCALE // op
            if qty == 0:
                return
            self.btc -= amount
            self.pos[asset] += qty
        else:  # sell
            qty = amount if amount < self.pos[asset] else self.pos[asset]
            if qty == 0:
                return
            proceeds = qty * op // SCALE * FEE_KEEP // 10000
            self.btc += proceeds
            self.pos[asset] -= qty

    def _qualifies(self, asset):
        h = self.hist[asset]
        if len(h) <= LOOKBACK:
            return False
        now = h[-1]
        old = h[-1 - LOOKBACK]
        return now * 10000 > old * (10000 + THRESH_BP)

    def decide(self, asset, line):
        self.hist[asset].append(line["close"])
        self.last_close[asset] = line["close"]
        eq = self.equity()
        if eq > self.peak:
            self.peak = eq

        # Portfolio drawdown breaker (latching).
        if self.held[asset] or any(self.held.values()):
            if eq * 10000 < self.peak * (10000 - DD_BREAK_BP):
                self.breaker_on = True
        if self.breaker_on:
            if self.pos[asset] > 0:
                self.held[asset] = False
                return ("sell", 100)
            return None

        # Rebalance checks only on rebalance steps (never on step 0).
        if self.step % REBALANCE != 0 or self.step == 0:
            return None
        if len(self.hist[asset]) <= LOOKBACK:
            return None
        if asset in self.pending:
            return None
        quals = [a for a in ASSETS if self._qualifies(a)]
        if asset in quals and not self.held[asset]:
            n = len(quals)
            pct = 100 // n if n > 1 else SINGLE_CAP
            self.held[asset] = True
            return ("buy", pct)
        if asset not in quals and self.held[asset]:
            self.held[asset] = False
            return ("sell", 100)
        return None

    def on_line(self, line):
        asset = line["asset"]
        if self.cur_t is None or line["t"] != self.cur_t:
            self.cur_t = line["t"]
            self.step += 1
        self._settle_pending(asset, line)
        action = self.decide(asset, line)
        if action is None:
            return {"action": "hold"}
        kind, pct = action
        eq = self.equity()
        if kind == "buy":
            spend = eq * pct // 100
            reserved = sum(a for (k, a, _s) in self.pending.values()
                           if k == "buy")
            if spend <= 0 or spend > self.btc - reserved:
                self.held[asset] = False
                return {"action": "hold"}
            self.pending[asset] = ("buy", spend, self.step)
            return {"action": "buy", "pct": pct}
        # sell
        if self.pos[asset] == 0:
            self.held[asset] = False
            return {"action": "hold"}
        amount = (eq * pct // 100) * SCALE // self.last_close[asset]
        if amount >= self.pos[asset]:
            amount = self.pos[asset]
        if amount == 0:
            self.held[asset] = False
            return {"action": "hold"}
        self.pending[asset] = ("sell", amount, self.step)
        return {"action": "sell", "pct": pct}


def main():
    bot = Bot()
    out = sys.stdout
    for raw in sys.stdin:
        raw = raw.strip()
        if not raw:
            continue
        try:
            line = json.loads(raw)
            line["close"] = int(line["close"])
            line["open"] = int(line["open"])
            line["t"] = int(line["t"])
        except (ValueError, KeyError, TypeError):
            out.write('{"action":"hold"}\n')
            out.flush()
            continue
        decision = bot.on_line(line)
        out.write(json.dumps(decision, separators=(",", ":")) + "\n")
        out.flush()


if __name__ == "__main__":
    main()
