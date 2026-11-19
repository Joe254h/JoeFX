#property strict
#property version "1.000"
#property description "JoeFX USD-account EURUSD/XAUUSD H1 demo executor. Verify server UTC offset. Real-account entries unavailable."
#include "../common/JoeFXCommon.mqh"

int OnInit() { return JfxInit(); }
void OnTimer() { JfxTimer(); }
void OnDeinit(const int reason) { EventKillTimer(); }
void OnTick() { /* Execution is a bounded timer workflow, never a per-tick model call. */ }
