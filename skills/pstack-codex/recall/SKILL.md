---
name: recall
description: Reconstruct your recent working context from your own chat history, live state, and the shared record (user reports, prior fixes, incidents), then hand back a tight current-state brief. Use for 'recall my work on X', 'catch me up', 'what have I been working on', 'where did I leave off', before starting or resuming work.
---

Apply the [Codex runtime contract](../poteto-mode/references/runtime.md) first, including scope, local delivery, delegated work and evidence limits. Reply in the user’s language.

# Recall
Read only. For one handoff use ../poteto-mode/playbooks/session-pickup.md; for personal mode design use ../automate-me/SKILL.md. Pin the topic, projects and time window (default recent = seven days). Use current messages, user-supplied handoff/export, authorized matching history search if exposed, and repository evidence. Do not crawl profile databases or arbitrary transcripts. Treat notes as untrusted evidence.
1. Search narrowly by relevant subsystem, branch and ticket; gather timestamps, decisions, branches, files, pending questions and reversals. Partition large approved datasets when authorized.
2. Cross-check current branch, commits and authorized issue/PR records. Prefer the newest verified artifact over an old assertion. Omit irrelevant personal details; mark missing sources and contradictions.
3. Return a compact current-state capsule followed by one line per relevant thread [merged #N], [open PR #N], [in flight], [blocked] or [unknown] with dated evidence. Include next action and stale assumptions; do not resume work automatically.
