---
name: arena
description: Spawn N parallel candidates at the same task, pick a base, graft the strongest parts of the losers into it. Use for $arena, 'arena this', 'throw it in the arena', or when one attempt at a non-trivial artifact would lock in the wrong shape.
---

Apply the [Codex runtime contract](../poteto-mode/references/runtime.md) first, including scope, local delivery, delegated work and evidence limits. Reply in the user’s language.

# Arena
Use for competing attempts at the SAME deliverable. Do not create external branches or PRs. Track phases on the parent checklist.
## Phase A: Frame
1. Specify the artifact, constraints, baseline and one common acceptance command. Keep the identical brief independent of any candidate solution.
2. Pre-register 3–6 discriminating criteria and hard vetoes; keep the rubric for the judges.
3. Read ../poteto-mode/references/runtime.md and the profile. Use two or three authorized native subagents within budget, preferably distinct perspectives (minimal diff, data model, failure tolerance). Use a requested available multi-model panel only if permitted; otherwise disclose same model. If unavailable, use serial variants and report lack of independence.
4. Assign each a separate copy rooted at a checked absolute path, including the same scoped uncommitted inputs. Use labeled work/ directories or dedicated worktrees. Never share mutable outputs. Record exact paths and baseline revision.
## Phase B: Fan out
For an authorized arena, start independent native workers using ../poteto-mode/worker.md. Pass no sibling answers, only the task, source pointers, boundary, output path and required checks. Collect artifacts, evidence and short rationale. Limit retries to one per missing artifact. Record dropouts; fewer than two actual variants means no competition.
## Phase C: Cross-judge
Remove names, model, branch and timing clues. Give a separate read-only judge the same rubric and paths. Prefer a different available model when requested; if absent record the lost diversity. Score independently before seeing the judge. No judge available → mark skipped.
## Phase D: Pick
Read every candidate. Apply vetoes before scoring each criterion. Resolve disagreement using an experiment. Break ties on smaller API and clearer ownership. Reject all if no candidate clears the gates.
## Phase E: Graft
Take the strongest coherent base; manually integrate only compatible improvements from the others. Preserve license, caller contracts and one owner per invariant. If demands conflict, revisit the brief instead of averaging implementations.
## Phase F: Verify
Rerun original acceptance, negative and regression cases on the actual synthesized tree. Verify each adopted claim by its exact command. Return one result, matrix, rejected trade-offs, dropouts, grafts and remaining gaps.
