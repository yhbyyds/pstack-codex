---
name: swarm
description: Fan out N parallel workers, drain them, and return one report. Use for $swarm, 'swarm this', or parallel coverage, races, gauntlets, and exploration.
---

Apply the [Codex runtime contract](../poteto-mode/references/runtime.md) first, including scope, local delivery, delegated work and evidence limits. Reply in the user’s language.

# Swarm
Use native Codex workers for requested parallel coverage. Read ../poteto-mode/references/runtime.md. Define done, exact revision, pass/fail evidence and limits. Partition into distinct slices, race equal briefs, or mix. For a race declare first verified pass, rank-all, or best-of before starting.
1. Set a blocking gate before fan-out, then assign files and outputs with no overlapping writes. A measurement brief fixes workload, order, sample count and machine; serialize benchmark measurements that would contend.
2. Launch available subagents in bounded waves using ../poteto-mode/worker.md. Each brief stands alone. Never assume a remote workspace. Each result must record PASS / ISSUES / BLOCKED with actual revision, method, all verified issues, artifact and exact command. Use serial slices and disclose if native workers cannot run.
3. Drain all assigned work, recheck evidence, deduplicate same-root findings and retry missing results once. Coverage requires every slice; a gap cannot pass. For first-pass races stop remaining workers only when output is independently confirmed and state preserved.
4. Consolidate a coverage matrix with revision, owner, result, evidence, dropped lanes, race decision and gaps. Never overwrite another worker's changes or publish raw logs.
