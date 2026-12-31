---
name: setup-pstack
description: Configure pstack-codex preferences only when the user requests pstack settings, model roles or workflow budgets. Does not change Codex configuration.
---

Apply the [Codex runtime contract](../poteto-mode/references/runtime.md) first, including scope, local delivery, delegated work and evidence limits. Reply in the user’s language.

# Configure pstack only
Show the effective profile and available tools with `& @@NODE_PS@@ "<sibling poteto-mode>/scripts/pstack.mjs" profile` and `... doctor`. Ask only about unresolved preferences when a change is requested. The profile is optional, strictly data, stored under CODEX_HOME/pstack-codex/profile.json (default ~/.codex/pstack-codex/profile.json). Never edit Codex config, credentials or other skills to configure pstack.
- `& @@NODE_PS@@ "<script>" configure '{"workers":2,"iterations":6,"minutes":30,"style":"balanced"}'` (PowerShell 7). Valid styles: light = minimize ceremony, balanced = normal, rigorous = extra negative and boundary checks. workers 1–4, iterations 1–50, minutes 1–180 are ceilings, not entitlements. Set workers to 1 for serial execution.
- Optional roles object: keys implementation, review, prose, verification; each value is an array of 1–4 model identifiers or ["inherit"]. Confirm actual available models first. A saved choice is only a preference; only specify a model when the user and runtime permit it. Panels prefer distinct families, explicitly record when unavailable. If the host cannot enumerate, keep inherit. Do not change provider credentials.
- Write only an explicitly requested change. The tool validates the whole merged profile and retains the prior file. Re-read profile and show effective fields and backup location. Effective session overrides always take precedence; invalid profile → explain, use safe defaults without overwriting it.
