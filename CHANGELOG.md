# Changelog

## 1.0.1 — First public release candidate

- Packages the Windows adaptation as source plus a separately built offline installer. Includes 62 skill entries, 22 playbooks, two agent roles and three command hooks.
- Adds pinned dependency downloads, checksums, bilingual onboarding and isolated acceptance tests.
- Checks for an overriding AGENTS.override.md even when config.toml is absent.
- Refuses to take ownership of pre-existing skill folders, including empty ones.
- Keeps account state, project notes, cached indexes, specialist inventories and experimental services out of the repository and installer.

### Migration

This version does not overwrite an existing pstack deployment. Keep the original archive to uninstall its matching release first. Back up local customizations before changing versions. No unattended migration of trust settings is provided.
