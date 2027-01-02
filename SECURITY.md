# Security and local data / 安全与本地数据

## Before trusting a kit

Review the exact release, installer and three commands. The ZIP is not code-signed. A SHA-256 file detects changes relative to a trusted checksum; a checksum obtained from the same compromised source is not proof of authorship. Do not run an untrusted kit to check itself.

- The installer writes two skill trees, two role definitions, the hook scripts, their private runtimes and an installation receipt. It merges its own block into AGENTS.md and groups into hooks.json. It does not approve hooks, replace config.toml, or install a background service.
- The two prompt hooks can read instructions, skill metadata and necessary local configuration. The skills hook receives the current prompt for matching. Its index can include descriptions, paths represented by hashes and session-related metadata. The rule watcher stores change fingerprints.
- The Stop hook can inspect a bounded portion of the current local transcript for evidence relevant to a missed lesson. A qualifying case can request an additional model turn. Project lessons are local, unencrypted Markdown, not a secrets store. Instructions, candidate names and recalled information can enter model context.
- Indexes, guard data and notes live under CODEX_HOME/pstack-codex. Installation backups under CODEX_HOME/backups may contain personal rules or command strings. Uninstall keeps these data and user-controlled hook trust. Never distribute the installed home as a release.
- The verification runner is not a sandbox. Only run tests from a reviewed, trusted checkout. External actions, third-party plugins, project tools and account usage remain subject to your own permissions and costs.

## Optional integration

With a compatible Evolution installation, PStack runs the registered Evolution runtime inside its existing commands. Review both packages and their checksums. The bridge validates modules against the local receipt on each call. A matching receipt checks integrity against installation data, not publisher identity. Verified records and project fingerprints live under CODEX_HOME/pstack-evolution. The configured model may receive recalled notes. Disabling the optional skill alone does not disable the hooks.

## Reporting a vulnerability

Use GitHub private vulnerability reporting if the repository has it enabled. Otherwise ask the maintainer for a private contact method without disclosing exploit details. Provide the release tag, Windows and Codex versions, a minimal synthetic reproduction and the observed result. Do not post tokens, prompts, chat logs, user directories, databases, or full configuration files.

## 中文摘要

安装器不替你信任钩子。规则和技能索引、收尾检查以及项目笔记都涉及本地数据；部分摘要可能进入模型上下文。经验为明文，卸载后仍保留。不要上传个人配置、笔记、备份、密钥或完整日志。发现安全问题请私下报告，并只使用可公开的合成复现。
