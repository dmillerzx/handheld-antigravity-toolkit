# GEMINI.md — Gemini Directives

All workspace rules, canonical RP5 storage layout, operational invariants, and on-demand skill pointers are consolidated in [AGENTS.md](./AGENTS.md) to avoid duplicate context loading.

- For the **29 Laws of Schema Verification**, **Provisioning Checklist**, **Standalone 3D Profiles**, and **Package IDs**, activate the `rp5-provisioning` skill (`.agents/skills/rp5-provisioning/SKILL.md`).
- For performance sign-off and APK releases, follow [`.agents/rules/rp5-benchmark-gate.md`](.agents/rules/rp5-benchmark-gate.md); for every-turn `LATEST_TURN.md` endings, follow [`.agents/rules/latest-turn-handoff.md`](.agents/rules/latest-turn-handoff.md).
- Prefer parallel read/search calls, targeted `StartLine`/`EndLine` file reads, and `flash`/`flash_lite` subagents for broad read-only scans.
