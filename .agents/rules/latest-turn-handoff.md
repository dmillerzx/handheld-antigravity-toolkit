---
trigger: always_on
description: Strict every-turn LATEST_TURN.md 4-line handoff contract so cplt is never stale.
---

# Every-Turn Handoff Contract (`LATEST_TURN.md`)

1. **Update `LATEST_TURN.md` at the end of every turn**—including whenever you pause to ask a question or hit a blocker—so `cplt` is never stale.
2. **Strict 4-line schema** (plus title line):
   - **Done:** [exact commits/files/profiles completed this turn]
   - **Blocked / Waiting:** [exact question or blocker, or "None"]
   - **Next:** [exact next action + recommended model/effort]
   - **Session:** [Continue / Fresh recommended (<reason>)]
3. **Sync `handoffs/rp5-ports.md`** (< 40 lines) whenever RP5 or Android port state changes (do not auto-read `handoffs/*.md` on startup unless referenced).
