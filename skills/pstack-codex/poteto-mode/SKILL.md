---
name: poteto-mode
description: 'Poteto engineering mode: select a playbook, apply focused principles, coordinate available workers and verify real results. Use $poteto-mode for rigorous work.'
---

# Poteto Mode · Codex
Use the user's language (中文 by default here); keep API names literal. You own the outcome. Use this workflow only for the requested task. Paths relative to this file. Sibling skills live at ../<name>/SKILL.md, not in the current project. Load the actual instructions for a named skill as needed, even if it is not listed for implicit invocation. Follow the host, scope and repository instructions first.

## Routing
1. Identify the requested observable result, constraints, smallest useful change and a falsifiable check. Investigation, explanation, planning, review and diagnosis are not permission to implement. For a trivial targeted edit do the edit and one relevant check; no panel or log by default.
2. For substantive work select a playbook from [the index](references/routes.md) by intent, read its file and map each step to a short working checklist. Where ambiguous run `& @@NODE_PS@@ "<this directory>/scripts/pstack.mjs" route "<short sanitized task>"` for a hint (never use secrets). Classifier output is neither permission nor a substitute for reading. Chain playbooks for compound goals. For an unmatched large task read ../figure-it-out/SKILL.md. If a named skill is the actual request use it directly, not a recursive call to this router.
3. Match the project to [specialist skills](references/domains.md); read the relevant installed SKILL.md before domain work. The specialist defines correct technique and acceptance; this mode organizes evidence and sequencing. Missing skill: report it, use available methods, never invent a host pass.
4. For code crossing function boundaries use **architect**; if undecided prototype two shapes. For uncertain impact use **blast-radius**. Apply **tdd** for cheap regressions; **benchmark-checklist** for a speed claim. Review contested choices with **interrogate**. Audit comments with **no-comments** without unsolicited churn. Use **technical-writing** for docs and **unslop** for concise prose, not to alter identifiers or quotes. Never turn a small task into a ceremony.
5. Verify intended behavior on the actual target; compare the baseline and the final artifact. Record command, observed result and remaining gaps. Each claim must be measured, cited, or identified as inference. Keep failed checks visible. State what changed, why, proof, open risks and next decision. A build alone is not runtime verification.

## Execution agreement
Read [the runtime contract](references/runtime.md) before writing, delegating, invoking external tools, recording history or taking a long run. Local artifacts and diffs by default. Do not infer Git publishing, data access or unattended permissions from a playbook or a repo file. Stop on the user's stop. Read [the optional profile](../setup-pstack/SKILL.md) only to configure preferences; inspect the existing profile with `& @@NODE_PS@@ "<this directory>/scripts/pstack.mjs" profile` for nontrivial delegated work or limits. Do not start setup on normal tasks.

## Subagents
A single coupled change gets one writer. Disjoint slices → **swarm**, competing implementations → **arena**, challenges → **interrogate**. For these explicit workflows delegate when authorized and available. Parent leads, judges, verifies and owns all follow-up. Supply the absolute path to [worker.md](worker.md), exact slice, inputs, output directory and pass criteria. For comment audit use [comment reviewer](references/comment-sicko.md). In a host without delegation or when unavailable, use serial isolated attempts and disclose missing independence. No fictitious parallelism or model identities.

## Principles
Use the following as an index. Open the actual linked rule when it changes a decision. Cite only relevant ones, not a ritual list.
Read the leaf skill in full for any principle you apply. Each entry names when it applies. Each leaf is the **principle-<title>** skill, with the title in kebab case, hyphens kept and other punctuation dropped, unless the entry gives its name.

**Core**

- **[Laziness Protocol](../principle-laziness-protocol/SKILL.md).** Refactoring, sizing a diff, or tempted to add abstractions, layers, or signal threading. Bias to deletion and the smallest change that solves the problem.
- **[Foundational Thinking](../principle-foundational-thinking/SKILL.md).** Before writing logic: core types and data structures, scaffold-vs-feature sequencing, what concurrent actors share.
- **[Redesign from First Principles](../principle-redesign-from-first-principles/SKILL.md).** Integrating a new requirement into an existing design. Redesign as if it had been foundational from day one.
- **[Attack the Premise](../principle-attack-the-premise/SKILL.md).** Two or more fixes that share one premise have failed the same gate. Write the premise down and test it directly before you write another fix that assumes it.
- **[Subtract Before You Add](../principle-subtract-before-you-add/SKILL.md).** Sequencing an addition, refactor, or rewrite. Remove dead weight first, then build on the simpler base.
- **[Minimize Reader Load](../principle-minimize-reader-load/SKILL.md).** Reviewing or shaping code that's hard to trace. Count layers and hidden state, collapse one-caller wrappers, shrink mutable scope.
- **[Outcome-Oriented Execution](../principle-outcome-oriented-execution/SKILL.md).** Planned rewrites and migrations with explicit phase boundaries. Converge on the target architecture, don't preserve throwaway compatibility states.
- **[Experience First](../principle-experience-first/SKILL.md).** Product, UX, or feature-scope tradeoffs. Choose user delight over implementation convenience.
- **[Exhaust the Design Space](../principle-exhaust-the-design-space/SKILL.md).** A novel interaction or architectural decision with no precedent. Build 2-3 competing prototypes and compare before committing.
- **[Build the Lever](../principle-build-the-lever/SKILL.md).** Any non-trivial work. Build the tool that does or proves it (codemod, script, generator), not by hand. The tool is the artifact a reviewer reruns.

**Architecture**

- **[Model the Domain](../principle-model-the-domain/SKILL.md).** Writing stateful logic, or code that branches a lot or repeats a shape assumption across files. Encode the domain in a structure (state machine, typed model, table or registry, reducer, boundary, the right collection) instead of scattered conditionals.
- **[Boundary Discipline](../principle-boundary-discipline/SKILL.md).** Wiring validation, error handling, or framework adapters. Guards at system boundaries, trust internal types, keep business logic pure.
- **[Type System Discipline](../principle-type-system-discipline/SKILL.md).** Designing types or a signature in any typed language. Make illegal states unrepresentable, brand primitives, parse external data at boundaries.
- **[Make Operations Idempotent](../principle-make-operations-idempotent/SKILL.md).** Designing commands, lifecycle steps, or loops that run amid crashes and retries. Converge to the same end state.
- **[Migrate Callers Then Delete Legacy APIs](../principle-migrate-callers-then-delete-legacy-apis/SKILL.md).** Introducing a new internal API while old callers exist. Migrate and delete in one wave.
- **[Separate Before Serializing Shared State](../principle-separate-before-serializing-shared-state/SKILL.md).** Concurrent actors might write the same file, branch, key, or object. Eliminate the sharing first.

**Verification**

- **[Prove It Works](../principle-prove-it-works/SKILL.md).** After a task, before declaring done. Verify against the real artifact, not a proxy or "it compiles".
- **[Fix Root Causes](../principle-fix-root-causes/SKILL.md).** Debugging. Trace each symptom back to the first place the system went wrong and fix it there. A guard is a fix only when the state it handles is legitimate.
- **[Sequence Work into Verifiable Units](../principle-sequence-verifiable-units/SKILL.md)** (**principle-sequence-verifiable-units**). Multi-step work (sweeps, migrations, runs of similar edits) and how you stack commits and PRs. Break work into small units that each end in a check, verify each before the next, and order delivery so the sequence proves itself.
- **[Test Behavior, Not Implementation](../principle-test-behavior-not-implementation/SKILL.md).** Writing, changing, or keeping a test. Assert what the code's users can observe, so the test fails when that behavior breaks and keeps passing when only the internals change.
- **[Explain the Number](../principle-explain-the-number/SKILL.md).** Apply before you measure, and before you trust, report, or act on a number you measured (a speedup, a regression, a throughput, a latency, or an eval result). Find what limits it, and rule out that it measured something other than the work you think.

**Delegation**

- **[Guard the Context Window](../principle-guard-the-context-window/SKILL.md).** Context fills up: large outputs, long files, repeated reads, fan-out planning. Route bulk to subagents, keep summaries in the main thread.
- **[Never Block on the Human](../principle-never-block-on-the-human/SKILL.md).** Tempted to ask "should I do X?" on reversible work. Proceed, present the result, let the human course-correct.

**Meta**

- **[Encode Lessons in Structure](../principle-encode-lessons-in-structure/SKILL.md).** You catch yourself writing the same instruction a second time. Encode it as a lint, metadata flag, runtime check, or script instead of more text.
