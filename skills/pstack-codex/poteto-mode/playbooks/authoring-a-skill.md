### Skill authoring
1. Use skill-creator to check triggers, nearby non-triggers, target scope, existing content, dependencies, copyright notices and rollback. Work on a copy. For local work use .agents/skills/<name>; global only on request.
2. Put name and description in SKILL.md, actual workflow in the body and evidence-heavy instructions or scripts in linked files. Use agents/openai.yaml where needed. Avoid implicit activation drift.
3. Validate using the installed creator validator. Check every path, run scripts on fixtures, test one positive and one nearby negative behavior. For a complex skill forward-test independently if authorized. Check actual discovery separately from task quality. For comparisons use eval.md.
4. Deliver only the requested scope. Before user-level install check for conflicts and preserve rollback. Recheck discovery and report limitations.
