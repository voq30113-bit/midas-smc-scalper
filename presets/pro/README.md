# MIDAS Pro presets (Exness Pro, real, portable MT5 at C:\MT5_Cent)

Seven bots for the small high-risk account. The risk setup is "Kelly cap 4% + v3.2 2%" (research/FINDINGS.md, top section).
The presets are built by `tools/make_pro_presets.py` from the exact tester .set files of the MT5 $200 runs (mb200_*), so
the EA binary and inputs match the backtest. Copies of the .set files are in C:\MT5_Cent\MQL5\Presets.

| Chart | EA | Preset | Magic | Risk / trade |
|---|---|---|---|---|
| XAUUSD M5 | MIDAS_SMC_v45.ex5 | MIDAS_pro_XAU.set | 590001 | 3.93% |
| US30 M5 | MIDAS_SMC_v45.ex5 | MIDAS_pro_US30.set | 590021 | 1.57% |
| DE30 M5 | MIDAS_SMC_v45.ex5 | MIDAS_pro_DE30.set | 590023 | 2.96% |
| USTEC M5 | MIDAS_SMC_v45.ex5 | MIDAS_pro_USTEC.set | 590024 | 2.57% |
| BTCUSD M5 | MIDAS_SMC_v45.ex5 | MIDAS_pro_BTC.set | 590026 | 3.79% |
| ETHUSD M5 | MIDAS_SMC_v45.ex5 | MIDAS_pro_ETH.set | 590027 | 4.00% |
| XAUUSD M5 (second chart) | MIDAS_Gold_SMC_v3.2.ex5 | MIDAS_pro_V32.set | 590032 | 2.00% |

Changes from the backtest set:
- Magic numbers are 5900xx and the comment is MIDAS_pro. The demo bots use 5800xx.
- InpMaxRiskPct equals the base risk, so the EA never scales risk up.
- The six v45 bots share a 30% open-risk cap across magics 590000–590999. This matches the shared-account replay; in the tester each bot had its own 100% cap.
- Everything else is unchanged: daily loss stop 60%, ladder, ratchet and capital floor off, and the profile file `MIDAS\profile_<SYMBOL>.ini`. That profile is the same one the demo bots use, so the Agent's spread gates and news pauses apply here too.

On 2026-12-21 the Pro account had the same symbol specs and spreads as the demo account the backtests came from: min lots XAU/BTC 0.01, US30/USTEC 0.05, DE30 0.07, ETH 0.1.

## Balance tiers (by hand: the EA does not do this)

At each balance step, set InpBaseRiskPct and InpMaxRiskPct to the values in the table:

| Balance | ≤ $10k | $10–20k | $20–35k | $35–60k | $60–100k | ≥ $100k |
|---|---|---|---|---|---|---|
| Factor | 100% | 85% | 70% | 55% | 45% | 37.5% |
| ETH | 4.00 | 3.40 | 2.80 | 2.20 | 1.80 | 1.50 |
| XAU | 3.93 | 3.34 | 2.75 | 2.16 | 1.77 | 1.47 |
| BTC | 3.79 | 3.22 | 2.65 | 2.08 | 1.71 | 1.42 |
| DE30 | 2.96 | 2.52 | 2.07 | 1.63 | 1.33 | 1.11 |
| USTEC | 2.57 | 2.18 | 1.80 | 1.41 | 1.16 | 0.96 |
| v3.2 | 2.00 | 1.70 | 1.40 | 1.10 | 0.90 | 0.75 |
| US30 | 1.57 | 1.33 | 1.10 | 0.86 | 0.71 | 0.59 |

## Expect

On the $200 replay from 01/2025, the max drawdown was about 47% and the Monte Carlo bust rate (account halved) was about 3%. Losing months of −13% to −29% happened. Gold is a little optimistic in M1 OHLC; on real ticks the live gold bot made about 1/4 less.

## Attaching

Open each chart and drop the EA on it. In the Inputs tab, click Load and pick the preset. Then tick Allow Algo Trading.
