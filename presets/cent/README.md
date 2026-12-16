# MIDAS cent presets (Exness Standard Cent, portable MT5 at C:\MT5_Cent)

Four bots, 3% risk per trade, from the live demo configs (x17). Backtest basis: research/FINDINGS.md,
"Backtest MT5 trên tài khoản cent thật" (US30c dropped: its spread data lets twice the trades through and the edge vanishes).

| Chart | EA | Preset | Magic |
|---|---|---|---|
| XAUUSDc M5 | MIDAS_SMC_v44.ex5 | MIDAS_cent_XAU_v44.set | 590001 |
| USTECc M5 | MIDAS_SMC_v41.ex5 | MIDAS_cent_USTEC_v41.set | 590024 |
| BTCUSDc M5 | MIDAS_SMC_v43.ex5 | MIDAS_cent_BTC_v43.set | 590026 |
| ETHUSDc M5 | MIDAS_SMC_v43.ex5 | MIDAS_cent_ETH_v43.set | 590027 |

Changes from the live demo bots: InpBaseRiskPct/InpMaxRiskPct 3, no ladder/ratchet, InpMaxNotionalX 0, capital floor off,
open-risk cap 30% across magics 590000-590999, daily loss stop 60% (as backtested), InpProfileFile = the standard symbol's
profile (spread gates and news pauses set by the MIDAS Agent apply to the cent bots too).
Copies of the .set files are in C:\MT5_Cent\MQL5\Presets (Load in the EA's Inputs tab).
