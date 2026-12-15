// Strategy-tester bar dumper: writes every closed M1 bar (time, OHLC, tick volume, spread) of the tested symbol to
// Common\Files\MIDAS\m1\<SYMBOL>_M1.csv. The live terminal caps history at "Max bars in chart" (100k M1 bars, ~70 days);
// the tester does not, so running this EA over 2022-2026 in "1 minute OHLC" mode exports the full Exness M1 history.
// No trading functions. Compiled under a listed test-build name because the terminal only sees EA files present at start.
#property strict
int h = INVALID_HANDLE; datetime last = 0; int dg = 2;
int OnInit()
{
   FolderCreate("MIDAS\\m1", FILE_COMMON);
   h = FileOpen("MIDAS\\m1\\" + _Symbol + "_M1.csv", FILE_WRITE | FILE_ANSI | FILE_TXT | FILE_COMMON);
   if(h == INVALID_HANDLE) return INIT_FAILED;
   dg = (int)SymbolInfoInteger(_Symbol, SYMBOL_DIGITS);
   FileWriteString(h, "point," + DoubleToString(SymbolInfoDouble(_Symbol, SYMBOL_POINT), 8) + "\n");
   return INIT_SUCCEEDED;
}
void OnTick()
{
   datetime t = iTime(_Symbol, PERIOD_M1, 1);
   if(t <= last) return;
   MqlRates r[];
   int n = CopyRates(_Symbol, PERIOD_M1, last == 0 ? t : last + 60, t, r);   // every bar closed since the last write
   for(int k = 0; k < n; k++)
      if(r[k].time > last)
         FileWriteString(h, StringFormat("%I64d,%s,%s,%s,%s,%I64d,%d\n", (long)r[k].time, DoubleToString(r[k].open, dg), DoubleToString(r[k].high, dg),
                                         DoubleToString(r[k].low, dg), DoubleToString(r[k].close, dg), r[k].tick_volume, r[k].spread));
   last = t;
}
void OnDeinit(const int reason){ if(h != INVALID_HANDLE) FileClose(h); }
