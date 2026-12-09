# Strategy — BTC Ledger bot

## Objective

The score is `final BTC × (1 − worst drawdown)`, and a bot that
never trades is prize-ineligible. So the strategy is defence-first:
protect the equity curve, trade only when the odds are clearly in
our favour, and make sure at least one genuine trade happens.

## Entry — confirmed breakouts only

For each asset (ETH, SOL, RAY, all quoted in BTC) the bot keeps the
recent closes. It buys only when **both** hold:

- the close breaks above the highest close of the previous 20
  candles (~5 hours) — a real breakout, not noise; and
- momentum over the last 8 candles (~2 hours) is at least **+2%**.

One candle of strength is not enough (the naive momentum baseline
churns itself to ≈ 0.62 on the dev window doing exactly that);
a breakout plus sustained momentum is the smallest signal that
survived robustness checks on both halves of the dev dataset.

## Position sizing

- 25% of total holdings per buy — above the 20% minimum ticket,
  small enough that a stopped-out trade costs well under 1% of
  equity.
- At most 2 positions at once; the third asset must wait.

## Exit — trailing stop, time stop

- **Trailing stop 3.5%** below the highest close since entry:
  lets a real trend run while capping the give-back.
- **Maximum hold 64 candles (~16h)**: a position that goes nowhere
  is closed rather than left to drift into the final liquidation.
- After an exit, an 8-candle cooldown before re-entering that
  asset, to avoid paying the 0.3% fee twice on the same whipsaw.

## Portfolio guard

The bot tracks its own balance, positions and equity peak with the
replay's exact integer arithmetic. If equity falls 3.5% below its
peak, no new positions are opened — the drawdown term of the score
is worth more than any late recovery trade.

## Eligibility fallback

If the window reaches its last quarter (step ≥ 216 of 288) and no
trade has filled yet, the entry hurdle loosens (momentum ≥ +0.5%)
for one small trade with a tight 1% trailing stop and a 16-candle
maximum hold. This guarantees the ≥1-trade eligibility bar is met
without meaningfully risking the drawdown term.

## Why this shape

On the kit's dev dataset this scores ≈ **1.033** (final ≈ 1.049
BTC, worst drawdown ≈ 1.5%, 5 trades) versus ≈ **0.621** for the
candle-momentum baseline. Parameters sit on a plateau — trailing
stops of 3–5% and momentum hurdles of 2–3% all score ≈ 1.01–1.03 —
rather than at a single fitted peak, because the final window is
future data and robustness matters more than the last decimal.
