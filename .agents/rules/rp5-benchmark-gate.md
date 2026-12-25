---
trigger: model_decision
description: Compact RP5 performance benchmark gate invariant. Activate before performance sign-off or APK releases.
---

# RP5 Benchmark Gate Contract

1. **Black-Box Benchmark Gate (`scripts/benchmark_rp5_gate.py`)**: Before performance sign-off or tagging any RP5 Android release, run `python scripts/benchmark_rp5_gate.py --package <pkg> --duration 30` (add `--soak 300` for thermal soak checks). Report the **5-line scorecard** (`Avg FPS`, `1% Low`, `p99 ms`, `>16.67ms/>33.3ms`, `SurfaceFlinger --timestats`, `PSO compiles/max stall`, `Audio xruns`, `CPU vs. GPU split`, `PSS MB`, `Thermal/Clock drift`) — **never** dump raw logcat or telemetry streams into chat or handoffs.
2. **Live-Gameplay Confirmation (No Menu Scorecards)**: Always capture and visually inspect start + end `screencap` frames (and confirm active gameplay motion/HUD progression or live engine telemetry) around every 30s gate run. Never sign off on a scorecard collected on a 2D menu, profile prompt, difficulty select, or pre-match briefing screen.
