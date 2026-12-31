---
name: make-bot-ui
description: Build a scoped bot dashboard with authenticated webhook delivery, local mock testing and observable receipts.
---

Apply the [Codex runtime contract](../poteto-mode/references/runtime.md) first, including scope, local delivery, delegated work and evidence limits. Reply in the user’s language.

# Bot UI · provider adapter
Build a page that submits an allowlisted action to a user-configured webhook and shows its receipt. Grok Bot is an optional remote provider, not a Codex-native service. A page request does not authorize creation of a remote routine, account, tunnel or sending traffic.
1. Establish the required action set, approved target, provider payload schema and sender authentication from supplied documentation. For Grok Bot the operator selects the routine and configures its sender key locally in the server's secret store. Never ask for keys in chat. Without an approved endpoint use a local mock receiver with the same schema; label it.
2. Build a small app in the project's existing stack. Bind to loopback, keep provider URL and key server-side. Each named button sends a same-origin authenticated POST with CSRF protection, typed action ID, permitted parameters, unique operation ID and a bounded body. No user-supplied destination or arbitrary commands. Map IDs to fixed server templates; require intentional confirmation for consequential actions. Show queued, running, confirmed, failed and uncertain states distinctly.
3. On the server verify method, origin, session, schema, destination allowlist, rate, idempotency and timeout. No redirects or secrets in the page, logs, query string or client bundles. Use the documented sender header. The receiver rechecks identities and authorization, treats content as data and returns an opaque receipt. Retry only when safe, deduplicate wakes, verify completion separately.
4. Test using a local stub: single click, double click, invalid input, wrong origin, rejection, timeout and unknown outcome. Check visible behavior in the conversation's built-in browser. Connect externally only on explicit request with confirmed scope and available connector. A private remote share is separate, authenticated, never implicitly provisioned. Report URL, mock/live status, tests and how to stop the local server.
