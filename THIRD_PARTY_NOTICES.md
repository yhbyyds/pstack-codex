# Third-party notices

PStack for Codex is an independent Windows adaptation. It is not an official product of, or endorsed by, OpenAI, Cursor, xAI, or the upstream maintainer. Product names identify compatibility.

## Source distribution

- **pstack 0.15.51**, copyright (c) 2026 Lauren Tan. Derived from [cursor/plugins, revision af458a9](https://github.com/cursor/plugins/tree/af458a9b16b38f5777f6961c27cd628910380dfa/pstack). Original MIT text: `skills/pstack-codex/LICENSE`; provenance: `skills/pstack-codex/NOTICE.txt`. Changes include Codex playbooks, launcher scripts, Windows-specific instructions, local routing and packaging. The original notices remain in place.
- **Commander 14.0.0**, copyright (c) 2011 TJ Holowaychuk, MIT. The vendored subset and its license are under `skills/pstack-codex/poteto-mode/scripts/watch-pr/commander/`.
- The local memory and verification tools were inspired by the Brainmaxxing and Verification workflows. They are independent implementations, not a redistribution of a separate Claude or Cursor installation.
- The root MIT license covers this project's adaptations and additions. It does not replace third-party terms. The source tree includes the Node.js license bundle and additional runtime notices, not the runtime executables.

## Windows offline kit only

In the ZIP, source skill paths above are relative to `PStack/payload/`. Runtime paths below are relative to `PStack/payload/pstack-codex/rt/`.

| Component | Source | License supplied in the kit |
| --- | --- | --- |
| CPython 3.14.11, Windows x64 embeddable distribution | [Python.org](https://www.python.org/downloads/release/python-31411/) | `py/LICENSE.txt` (PSF and bundled notices) |
| PyYAML 6.0.5, CPython 3.14 x64 wheel | [PyPI](https://pypi.org/project/PyYAML/6.0.5/) | `py/Lib/site-packages/pyyaml-6.0.5.dist-info/licenses/LICENSE` |
| LibYAML 0.2.6 | [upstream license](https://github.com/yaml/libyaml/blob/0.2.6/License) | `licenses/LIBYAML.txt` |
| OpenSSL 3.5.10 in CPython | [OpenSSL](https://github.com/openssl/openssl/blob/openssl-3.5.10/LICENSE.txt) | `licenses/OPENSSL.txt` |
| Node.js 22.23.5, Windows x64 | [nodejs.org](https://nodejs.org/dist/v22.23.5/) | `node/NODE-LICENSE.txt` (including dependency notices) |

The build pins download URLs and SHA-256 values in `scripts/vendor.lock.json`. The kit includes its source and hash record in `VENDOR.txt`. Optional host tools such as Git, GitHub CLI, Lean and TLC are not bundled.

