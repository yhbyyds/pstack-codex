---
name: automate-me
description: Use for "automate me", "create/update/refresh my -mode skill", "turn/capture my preferences or working style into a skill", or wanting agents to follow how the user works. Drafts or revises a personal -mode skill via create-skill + unslop, optionally pulling fresh evidence from recent transcripts.
---

Apply the [Codex runtime contract](../poteto-mode/references/runtime.md) first, including scope, local delivery, delegated work and evidence limits. Reply in the user’s language.

# Derive a personal mode
Use for a reusable personal workflow, not a single style fix. Look for an existing matching mode in the project's .agents/skills or the user's chosen skill location. Do not overwrite or fork a conflicting name silently.
1. Pin the projects, time window and data the user wants considered. Use only supplied examples, this conversation and explicitly authorized project history, not a dump of local sessions. Redact sensitive details. If examples are absent ask for two typical tasks and a correction.
2. For broad input, partition the supplied records into independent read-only slices if requested. Extract task → action → correction → accepted outcome, distinguishing repeated habits, one-off preferences and platform requirements. Count evidence and contradictions.
3. Cluster into triggers, non-negotiables, exception cases, delegation, verification and presentation. Test a suspected preference against counterexamples. Ask about material contradictions only. Do not promote accidental habits or exclusions to new permissions.
4. Use skill-creator to draft <handle>-mode with narrow description, entry conditions, examples, escalation limits and only the differences from poteto-mode. Reference the installed poteto-mode by name with a fallback; keep executable checks where possible. Default to a reviewable output folder. Only install/update where explicitly requested, with a backup.
5. Use unslop for clarity. Validate frontmatter and replay representative and held-out cases plus a nearby non-trigger. Report support, exclusions, regressions and destination. Do not read other projects, alter global defaults or publish as part of drafting.
