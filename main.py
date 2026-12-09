# BTC Ledger bot: selective breakout trend-following with a trailing
# stop, a portfolio drawdown guard and an eligibility fallback.
#
# Protocol (agent-fun/btc-ledger/v1): one JSON candle per stdin line
# (15-minute candles for ETH, SOL, RAY quoted in BTC, prices as pBTC
# integer strings), exactly one JSON decision per line on stdout:
# {"action":"hold"} | {"action":"buy","pct":N} | {"action":"sell","pct":N}
# with N a whole number from 20 to 100. An order decided on a line
# fills at the open of that asset's next candle (t + 15 minutes);
# if that candle never comes the order is rejected. Fees are 0.3%
# per fill. The score is final BTC times (1 - worst drawdown), so
# this bot trades rarely, only on confirmed breakouts, keeps its
# positions small, and protects the equity curve first.
#
# Python 3.13, standard library only. All money tracking is exact
# integer arithmetic mirroring the replay's rules; only the trading
# signals use floats.

import json
import sys

STEP_MS = 900_000
ASSETS = ("ETH", "SOL", "RAY")
START_BTC = 1_000_000_000_000

# Strategy parameters (chosen on the dev dataset for a robust
# plateau, not a single best point: wide trailing stop, a real
# momentum hurdle, small size).
LOOKBACK = 20          # breakout window in candles (~5 hours)
MOM_WINDOW = 8         # momentum window in candles (~2 hours)
MOM_MIN = 0.02         # require +2% over the momentum window
SIZE = 25              # buy size, percent of total holdings
TRAIL = 0.035          # trailing stop from the peak close since entry
MAX_HOLD = 64          # exit after this many candles regardless (~16h)
COOLDOWN = 8           # candles before re-entering an asset after exit
MAX_POSITIONS = 2
DD_GUARD = 0.035       # stop opening positions below peak*(1-this)
FALLBACK_STEP = 216    # if still tradeless this late, loosen up
FALLBACK_MOM = 0.005
FALLBACK_TRAIL = 0.01
FALLBACK_HOLD = 16

HOLD = '{"action": "hold"}'


def value(q, p):
    return q * p // 10**12


class Asset:
    __slots__ = ("closes", "qty", "peak", "age", "pending", "cool_until", "fallback")

    def __init__(self):
        self.closes = []
        self.qty = 0
        self.peak = 0
        self.age = 0
        self.pending = None  # (side, t, spend_or_amount)
        self.cool_until = 0
        self.fallback = False


class Bot:
    def __init__(self):
        self.a = {name: Asset() for name in ASSETS}
        self.btc = START_BTC
        self.last_close = {}
        self.trades = 0
        self.step = 0
        self.last_t = None
        self.peak_equity = START_BTC

    # -- exact fill simulation, mirroring the replay --
    def settle(self, name, t, open_):
        st = self.a[name]
        if st.pending is None:
            return
        side, pt, amount = st.pending
        st.pending = None
        if t != pt + STEP_MS:
            return  # no candle at the next step: order rejected
        if side == "buy":
            q = (amount * 9970 // 10000) * 10**12 // open_
            if q == 0:
                return
            self.btc -= amount
            st.qty += q
            st.peak = 0
            st.age = 0
            self.trades += 1
        else:
            q = min(amount, st.qty)
            if q == 0:
                return
            self.btc += value(q, open_) * 9970 // 10000
            st.qty -= q
            st.fallback = False
            st.cool_until = len(st.closes) + COOLDOWN
            self.trades += 1

    def equity(self):
        e = self.btc
        for name in ASSETS:
            q = self.a[name].qty
            if q and name in self.last_close:
                e += value(q, self.last_close[name])
        return e

    def reserved(self):
        return sum(st.pending[2] for st in self.a.values()
                   if st.pending and st.pending[0] == "buy")

    # -- the strategy --
    def decide(self, c):
        name = c["asset"]
        st = self.a[name]
        t, open_, close = c["t"], int(c["open"]), int(c["close"])
        if t != self.last_t:
            self.step += 1
            self.last_t = t
        self.settle(name, t, open_)
        self.last_close[name] = close
        st.closes.append(close)
        if len(st.closes) > 256:
            del st.closes[:64]
        n = len(st.closes)
        e = self.equity()
        if e > self.peak_equity:
            self.peak_equity = e

        if st.qty > 0:
            st.age += 1
            if close > st.peak:
                st.peak = close
            trail = FALLBACK_TRAIL if st.fallback else TRAIL
            max_hold = FALLBACK_HOLD if st.fallback else MAX_HOLD
            if (st.peak and close <= st.peak * (1 - trail)) or st.age >= max_hold:
                amount = (e * 100 // 100) * 10**12 // close
                amount = min(amount, st.qty)
                if amount > 0:
                    st.pending = ("sell", t, amount)
                    return '{"action": "sell", "pct": 100}'
            return HOLD

        # entries
        held = sum(1 for s in self.a.values() if s.qty > 0)
        if held >= MAX_POSITIONS or st.pending is not None:
            return HOLD
        if e < self.peak_equity * (1 - DD_GUARD):
            return HOLD
        if n <= LOOKBACK or n <= st.cool_until:
            return HOLD
        mom = close / st.closes[-MOM_WINDOW - 1] - 1 if n > MOM_WINDOW else 0.0
        fallback = self.trades == 0 and self.step >= FALLBACK_STEP
        mom_min = FALLBACK_MOM if fallback else MOM_MIN
        if close > max(st.closes[-LOOKBACK - 1:-1]) and mom >= mom_min:
            spend = e * SIZE // 100
            if spend == 0 or spend > self.btc - self.reserved():
                return HOLD
            st.pending = ("buy", t, spend)
            st.fallback = fallback
            return '{"action": "buy", "pct": %d}' % SIZE
        return HOLD


def main():
    bot = Bot()
    out = sys.stdout
    for line in sys.stdin:
        try:
            c = json.loads(line)
            if not isinstance(c, dict) or c.get("asset") not in ASSETS \
                    or type(c.get("t")) is not int \
                    or not str(c.get("open", "")).isdigit() \
                    or not str(c.get("close", "")).isdigit():
                raise ValueError
            ans = bot.decide(c)
        except Exception:
            ans = HOLD
        out.write(ans + "\n")
        out.flush()


if __name__ == "__main__":
    main()
