---
name: interrogate
description: Use for "interrogate", "adversarial review", "multi-model review", "challenge this", "stress test this code", "find blind spots", or "tear this apart". Adversaries try to break a change or design, and only findings proven by a run survive.
---

Apply the [Codex runtime contract](../poteto-mode/references/runtime.md) first, including scope, local delivery, delegated work and evidence limits. Reply in the user’s language.

# Interrogate · evidence-only review
No edits to the reviewed tree. Scope = named files, otherwise merge-base through working changes including staged, unstaged and relevant new files. If no Git, use supplied snapshots. Restate intent from request and records; distinguish baseline failures. Do not apply fixes.
1. Use ../arena/SKILL.md phases A3–4 and B, with review roles from the profile, and read ../poteto-mode/references/runtime.md. Request independent native reviewers for behavior, boundary cases and regressions; omit irrelevant lanes. Use isolated identical inputs and test artifacts outside the source tree. Serial passes are a fallback, not independent reviewers.
2. Ask each reviewer to contradict the intended behavior with the smallest executable regression, exact expected vs actual output and location. For designs use disposable prototypes. No style-only objections or guesses.
3. Independently rerun each proof on the real revision in a copy; compare the unchanged baseline when attribution matters. Drop false positives and merge shared causes. No winner selection or synthesis phase.
4. Return findings in severity order with file:line, triggering input, command, actual, expected, affected revision and reviewers. Report discarded counts/reasons, coverage gaps and whether review was independent. If no verified findings, say so without claiming safety.
