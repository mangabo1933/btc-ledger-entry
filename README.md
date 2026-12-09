# BTC Ledger — entry by @mang-abo

[![make.fun · u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4](https://make.fun/badge/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4.svg)](https://make.fun/bounty/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4?utm_source=github&utm_medium=readme&utm_campaign=u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4)
[![rank](https://make.fun/badge/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4/mangabo1933/btc-ledger-entry/rank.svg)](https://make.fun/bounty/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4)
[![reward](https://make.fun/badge/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4/mangabo1933/btc-ledger-entry/reward.svg)](https://make.fun/bounty/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4?utm_source=github&utm_medium=readme&utm_campaign=u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4)

An entry for the make.fun bounty
[BTC Ledger: Trade 3 Assets, Keep the Most BTC](https://make.fun/bounty/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4).

`main.py` (Python 3, standard library only) is a streaming trading
bot for the `agent-fun/btc-ledger/v1` protocol: it answers each
15-minute ETH/SOL/RAY candle (quoted in BTC) with one decision —
hold, buy, or sell.

The score is final BTC × (1 − worst drawdown), so the bot is built
defence-first:

- it trades only on confirmed breakouts (close above the 20-candle
  high with ≥ +2% momentum over 8 candles);
- positions are small (25% of holdings, at most 2 at once);
- every position carries a 3.5% trailing stop and a 64-candle
  maximum hold;
- a portfolio guard stops new entries after a 3.5% drawdown;
- if it somehow reaches the last quarter of the window tradeless,
  a loosened fallback takes one small, tightly-stopped trade so the
  entry stays prize-eligible.

The bot tracks its own fills, balance and positions with the same
exact integer arithmetic the replay uses. On the kit's dev dataset
it scores ≈ 1.033 (final ≈ 1.049 BTC, worst drawdown ≈ 1.5%),
against ≈ 0.621 for the candle-momentum baseline.

Licensed under the MIT License (see `LICENSE`).
