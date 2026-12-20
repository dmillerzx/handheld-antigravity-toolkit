---
trigger: model_decision
description: Compact RP5 performance benchmark gate and LATEST_TURN.md session recommendation invariant. Activate before performance sign-off, APK releases, or ending a milestone turn.
---

# RP5 Benchmark Gate & Session Handoff Contract

1. **Black-Box Benchmark Gate (`scripts/benchmark_rp5_gate.py`)**: Before performance sign-off or tagging any RP5 Android release, run `python scripts/benchmark_rp5_gate.py --package <pkg> --duration 30` (add `--soak 300` for thermal soak checks). Report the **5-line scorecard** (`Avg FPS`, `1% Low`, `p99 ms`, `>16.67ms/>33.3ms`, `SurfaceFlinger --timestats`, `PSO compiles/max stall`, `Audio xruns`, `CPU vs. GPU split`, `PSS MB`, `Thermal/Clock drift`) — **never** dump raw logcat or telemetry streams into chat or handoffs.
2. **Session Ending Signal (`LATEST_TURN.md`)**: Always end `LATEST_TURN.md` with either `Session: Keep` or `Session: Fresh recommended (<reason>)` whenever a milestone lands, a repo switch is next, or context grows large.
