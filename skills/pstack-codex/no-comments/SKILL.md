---
name: no-comments
description: Audit scoped comments for redundant narration and stale workarounds. Preserve contracts, license and needed rationale.
---

Apply the [Codex runtime contract](../poteto-mode/references/runtime.md) first, including scope, local delivery, delegated work and evidence limits. Reply in the user’s language.

# Comment audit
Identify changed lines or explicit scope. Request the pstack_comment_reviewer read-only role for this review where permitted; otherwise apply [the same review brief](../poteto-mode/references/comment-sicko.md) directly. For each finding trace the nearby implementation and public contract. Reject deletions that remove rationale or tooling semantics. Never silence a failing linter. For an audit report the verified findings only. When edits are requested, remove only accepted redundant comments in scope, keep necessary directives, and run formatting, lint and affected tests. Report files, counts, kept exceptions and any proposed structural fixes separately.
