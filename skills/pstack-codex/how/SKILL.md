---
name: how
description: Use for "how does X work", code walkthroughs before changing something, and placement / ownership / layering questions ("where should this live", "which package owns this", "is this the right layer"). Explains subsystem architecture, runtime flow, onboarding mental models. Use why for motivation.
---

Apply the [Codex runtime contract](../poteto-mode/references/runtime.md) first, including scope, local delivery, delegated work and evidence limits. Reply in the user’s language.

# How
Trace the named path without changing files. Locate public entry points, call sites, types, state ownership, lifecycle, IO and error paths. Follow one concrete input end to end, including cancellation, retries or caching where they matter. Confirm using tests, logs or read-only examples. For broad subsystems use bounded read-only slices when requested. Lead with a one-sentence mental model, then a call chain or compact diagram, relevant file:line references and gotchas. Separate observed behavior from inferred paths. Historical motivation belongs to ../why/SKILL.md.
