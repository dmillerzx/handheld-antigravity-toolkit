---
trigger: always_on
description: Hard cap on retries and blind automation loops to prevent stalled turns and wasted tokens.
---

# Anti-Loop & Retry Cap Guardrail

1. **Tiered Retry Cap (Forward-Progress vs. True Loop)**:
   - **Forward-progress mechanical fixes:** Allow up to **6 build/fix attempts** when each compile/link run reveals a *new*, concrete error.
   - **Hard 2-attempt cap:** Stop immediately after **2 attempts** if you hit the **exact same error twice** (a true loop), on flaky/non-deterministic actions (`sendevent`, capture runs), or when an architectural decision is needed.
2. **Verify State Transitions Before Continuing**: When automating UI/device flows, check that the previous step actually changed state (e.g., screenshot moved past the target menu) before issuing follow-up steps. If the screen did not change, **stop** rather than re-running.
3. **Inspect Existing Artifacts Before Re-Capturing**: Before launching a new long-running capture/profile/repro run, analyze any captures, logs, or screenshots already collected.
4. **Escalate Early on Randomization / Unreachable States**: If randomized spawns, timing, or missing UI hooks prevent reaching the target state within 2 attempts, stop, report what was tried, and ask the user for a quick manual setup or next direction.
5. **Hard Blind-Repro & Step-Budget Cap**: When reproducing an unspecified bug (e.g., unknown level, angle, or visual symptom), check at most **2 candidate targets** (or ~8 tool calls on one step). If the defect is still not visibly confirmed, **stop wandering immediately**, report what was checked, and ask 1 targeted clarifying question instead of silently burning quota.
6. **No Silent Stalls on Multi-Task Prompts**: On multi-step requests, never let an unresolved Step 1 block visibility into completed work. If Step 1 hits the cap above, immediately checkpoint with the user, deliver any already-answered Q&A or isolated findings, put device displays to sleep, and ask how to proceed.
