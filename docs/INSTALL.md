# Windows x64 installation

[中文](../installer/README.md) · [Build from source](BUILD.md)

The offline kit targets Windows 10/11 x64 and a Codex version with local command hooks. You still need your own Codex installation and account. Only the installer is offline; Codex and specialist tools may require network access.

1. Get the release ZIP and matching SHA-256 file from a trusted source. In the download directory, use PowerShell:

~~~powershell
$file = 'pstack-codex-1.1.0-windows-x64'
$expected = (Get-Content -LiteralPath "$file.sha256" -Raw).Split(' ')[0]
if ((Get-FileHash -LiteralPath "$file.zip" -Algorithm SHA256).Hash -ne $expected) { throw 'Wrong checksum' }
~~~

2. Close Codex. Extract the complete ZIP into a short directory, such as C:\Tools. Do not run inside the ZIP, a synced or linked folder, an existing project, or your Codex home.
3. Review the scripts, then double-click **PStack\Install.cmd** as your normal Windows user. The target is CODEX_HOME or %USERPROFILE%\.codex. Existing AGENTS.md and hooks.json are backed up locally before merging. No global hook trust is copied.
4. Reopen the Codex CLI. Use **/hooks** to inspect the two UserPromptSubmit commands (agents_watch.py, skills_watch.py) and one Stop command (memory_watch.py). Expect the Python binary under pstack-codex\rt\py in your own Codex home. Approve only commands you have reviewed. See [Codex hooks](https://learn.chatgpt.com/docs/hooks).
5. Start a new chat. **Check.cmd** verifies the installed files and registration, not host policy or model actions.

## If installation stops

An existing component, conflicting rule, nonempty AGENTS.override.md, invalid configuration, blocked hooks or an unsupported path can prevent installation. Do not delete your Codex home. Resolve the reported conflict first. For managed versions 1.0.1 or 1.0.2, use Upgrade.cmd in the new kit. For a rollback or interrupted transaction, use Rollback.cmd. Undo changes across both products in reverse order.

## Uninstall

Close Codex and run **Uninstall.cmd** from the same release. It removes the managed block and commands, preserving unrelated edits when the managed sections remain intact. Changed managed files cause a refusal rather than an overwrite. Backups, local indexes, project notes and user-managed trust settings are retained. If an operation was interrupted, inspect the backups directory in your own Codex home before retrying. Never send that directory with a bug report.
