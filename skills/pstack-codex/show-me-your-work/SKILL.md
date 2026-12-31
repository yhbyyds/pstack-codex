---
name: show-me-your-work
description: 'Keep a reviewable decision trail for long-running or unattended work: a TSV log with one row per decision (what, why, evidence, result). Local by default; commit it when a reviewer needs the trail to trust the result. Use for $show-me-your-work, autonomous or multi-phase runs, or work a human reviews after stepping away.'
---

Apply the [Codex runtime contract](../poteto-mode/references/runtime.md) first, including scope, local delivery, delegated work and evidence limits. Reply in the user’s language.

# Public decision log
For long runs, record externally reviewable decisions, measurements, failed attempts, changes in scope, discarded hypotheses and evidence. No private reasoning, credentials, transcripts or unrelated information. Use a fresh work/<run>/decisions.tsv unless a target is provided. The parent is the sole writer.
`& @@NODE_PS@@ "<this directory>/scripts/log.mjs" "work/run/decisions.tsv" "phase" "decision" "observable reason" "artifact or command" "outcome"`
The tool creates an append-only UTF-8 TSV, escapes spreadsheet formulas and rejects a different header. Keep cells short, use ISO UTC timestamps. Correct a mistaken row with a later superseding row citing its timestamp; never rewrite history. For benchmark attempts include baseline, candidate, sample count, delta, gate and accepted/rejected verdict. Name the next check at pause.
At handoff inspect using `Import-Csv -LiteralPath 'work/run/decisions.tsv' -Delimiter ([char]9)`. Compare decisions to actual diffs and measurements. Where authorized ask a fresh reviewer to spot-check evidence, unproven claims, skipped steps and scope drift. Identify self-review honestly. Link the log and report actionable flags, even if none.
