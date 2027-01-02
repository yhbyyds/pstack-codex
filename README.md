# PStack for Codex

[简体中文](README.zh-CN.md) · [Installation](docs/INSTALL.md) · [Build and test](docs/BUILD.md) · [Security](SECURITY.md)

A Windows workflow toolkit for Codex. It helps Codex decide when to answer directly, when to use a specialist skill, and when to split a task across agents. Based on [Lauren Tan’s pstack](https://github.com/cursor/plugins/tree/af458a9b16b38f5777f6961c27cd628910380dfa/pstack). Independent adaptation, not an official Codex product.

**Windows x64** · **MIT** · **62 skill entries** · **22 playbooks** · **3 local command hooks**

## What changes in a real project?

> “Yesterday's fix broke the monthly export. Reproduce it, fix it and verify that totals are still correct.”

Codex can check the current project rules, look up a relevant project note, reproduce the failure, and run an approved test after the fix. If the task warrants it, a separate agent can review the change. A final check can flag a useful lesson that was not recorded. Asking a simple question does not require that entire workflow.

| Need | What the toolkit provides |
| --- | --- |
| Choose a workflow | [Routing instructions](installer/rules.md) and [playbooks](skills/pstack-codex/poteto-mode/playbooks) for bug fixes, features, performance work and more |
| Use existing skills | Local metadata indexing and up to three suggested matches. Third-party skills are not bundled or installed automatically. |
| Divide work | [Swarm](skills/pstack-codex/swarm/SKILL.md) for separate tasks, [Arena](skills/pstack-codex/arena/SKILL.md) for competing solutions, [Interrogate](skills/pstack-codex/interrogate/SKILL.md) for independent checks |
| Carry lessons forward | [Project memory](skills/pstack-project/references/memory.md) with scoped, plain-text notes, not a transcript archive |
| Check results | [Verification](skills/pstack-project/references/verification.md) plans and selected Python unittest or Node tests |

## Automatic integration

Install [pstack-evolution 0.2.0-beta.1](https://github.com/yhbyyds/pstack-evolution/releases/tag/v0.2.0-beta.1) in either order for verified lessons, cross-project proposals and feedback. Both tools use the same memory commands and the three PStack hooks. The skills hook adds matching notes and the Stop hook can capture verified test boundaries. Review both packages before trusting the commands.

Close Codex and use Upgrade.cmd from the new kit for an existing installation. Upgrade both products to activate integration. After changes, check /hooks and restart Codex. Undo changes in reverse order with each kit's Rollback.cmd. Removing Evolution restores basic project notes. Removing PStack restores Evolution's two hooks.

## Install

1. On Windows 10/11 x64 with Codex installed, download the **Windows x64 ZIP** and matching **.sha256** from [Releases](https://github.com/yhbyyds/pstack-codex/releases/tag/v1.1.0). GitHub’s automatic source archive is not the installer.
2. Verify the checksum, close Codex, and extract to a short local path outside your project and Codex home.
3. Double-click **Install.cmd**. Reopen the Codex CLI and use **/hooks** to review the three commands yourself. Start a fresh conversation after approval.

**Do not run the launchers in the source checkout.** If a release is not available, [build the offline ZIP](docs/BUILD.md). The installer includes Python, PyYAML and Node.js; it does not install a service, change PATH, transfer account credentials, or edit config.toml. The installer and some routing instructions use Chinese. Keep the same ZIP for **Check.cmd** and **Uninstall.cmd**.

## How it works

| Event | Local command | Purpose |
| --- | --- | --- |
| Before a prompt | [agents_watch.py](hooks/agents_watch.py) | Detect changes to effective project instructions and request a fresh read |
| Before a prompt | [skills_watch.py](hooks/skills_watch.py) | Check available local skill metadata and propose candidates |
| At completion | [memory_watch.py](hooks/memory_watch.py) | Check for an omitted lesson using the current turn’s evidence and request a guarded follow-up when justified |

Routing is guidance, not an enforcement mechanism. Active threads may need reopening. Model behavior, permissions, quotas, host support and installed tools affect results. Synchronous hooks add latency; delegation and follow-ups can consume additional tokens. The hooks do not grant access. Read [what is stored and what runs](SECURITY.md) before trusting them.

## Development

See [build and test instructions](docs/BUILD.md), [contribution rules](CONTRIBUTING.md) and [release history](CHANGELOG.md). This repository contains source and license notices, not ready-to-run runtime binaries, account state, project memory, or experimental servers.

[MIT license](LICENSE) · [Upstream and third-party notices](THIRD_PARTY_NOTICES.md)
