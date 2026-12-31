# Contributing

Start with [the build and test guide](docs/BUILD.md). Use an isolated Windows profile or the supplied disposable tests. Never use your real Codex home as a fixture.

1. Describe the observable behavior, platform, reproduction and expected outcome. Use synthetic examples.
2. Keep changes focused. Add a regression test. Update scripts/payload.txt only if a file belongs in the installed kit. Keep upstream license notices.
3. If changing routes.json, review the route patterns and update the pinned CURATED digest in hooks/skills_watch.py. Do not turn an unreviewed catalog into executable instructions.
4. Run the applicable checks and state what was not tested. Do not commit downloaded runtimes, built ZIPs, credentials, personal instructions, databases, prompts or screenshots containing user data.

By submitting a contribution, you agree that it may be distributed under the project's MIT license. See [security reporting](SECURITY.md) for sensitive issues.
