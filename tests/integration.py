"""Exercise offline kits in temporary profiles. Pass a folder containing PStack and Evolution."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import tempfile


def exercise(root, kits, order, previous):
    home = root / "home"
    project = root / "project"
    home.mkdir()
    project.mkdir()
    (project / "pyproject.toml").touch()
    settings = home / "hooks.json"
    original = b'{"hooks":{"SessionStart":[{"hooks":[{"type":"command","command":"echo keep"}]}]}}\r\n'
    settings.write_bytes(original)
    env = {key: os.environ[key] for key in ("SystemRoot", "WINDIR", "COMSPEC", "PATHEXT")}
    env.update(CODEX_HOME=str(home), USERPROFILE=str(root), HOME=str(root), TEMP=str(root), TMP=str(root),
               APPDATA=str(root), LOCALAPPDATA=str(root), PSTACK_NO_PAUSE="1",
               PATH=str(Path(env["SystemRoot"]) / "System32"))
    components = {
        "PStack": (home / "pstack-codex/rt/py/python.exe", home / "skills/pstack-project/scripts/memory.py"),
        "Evolution": (home / "pstack-evolution/rt/python.exe", home / "pstack-evolution/runtime/memory.py"),
    }

    def launch(component, action, count, source=kits):
        cmd = source / component / (action + ".cmd")
        subprocess.run([env["COMSPEC"], "/d", "/c", str(cmd)], env=env, cwd=project, timeout=120, check=True)
        groups = json.loads(settings.read_bytes())["hooks"]
        assert groups["SessionStart"] == json.loads(original)["hooks"]["SessionStart"]
        assert sum(len(group["hooks"]) for event in ("UserPromptSubmit", "Stop")
                   for group in groups.get(event, [])) == count

    def memory(component, *args):
        exe, script = components[component]
        data = subprocess.check_output([exe, "-I", "-S", "-B", "-X", "utf8", script, *args],
                                       cwd=project, env=env, timeout=20)
        return json.loads(data)

    first, second = order
    counts = {"Evolution": 2, "PStack": 3}
    launch(first, "Install", counts[first], previous or kits)
    launch(second, "Install", 5 if previous else 3, previous or kits)
    memory("PStack", "save", "alpha", "check array bounds", "--source", "fixture")
    if previous:
        launch(first, "Upgrade", 5)
        launch(second, "Upgrade", 3)
        launch(second, "Rollback", 5)
        launch(first, "Rollback", 5)
        launch(first, "Upgrade", 5)
        launch(second, "Upgrade", 3)
    assert memory("Evolution", "recall", "alpha")["hits"][0]["lesson"] == "check array bounds"
    lesson = ["save", "空行解析", "空行也应保留原始行号", "--source", "用例修前失败修后通过", "--verified"]
    ref = memory("PStack", *lesson)["ref"]
    assert memory("Evolution", "recall", "空行解析")["hits"][0]["ref"] == ref
    assert not memory("Evolution", *lesson)["changed"]
    for component in order:
        launch(component, "Check", 3)
    launch(first, "Uninstall", counts[second])
    launch(second, "Check", counts[second])
    launch(first, "Rollback", 3)
    assert memory("PStack", "review")["learned"][0]["ref"] == ref
    launch(first, "Uninstall", counts[second])
    launch(second, "Uninstall", 0)
    assert settings.read_bytes() == original
    print("PASS", order, "upgrade" if previous else "clean")


if __name__ == "__main__":
    if os.name != "nt" or not __debug__:
        raise SystemExit("Run on Windows with assertions enabled")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("kits", type=Path)
    parser.add_argument("--previous", type=Path, help="Extracted 1.0.1 and 0.1.0-beta.1 kits")
    args = parser.parse_args()
    for order in [("PStack", "Evolution"), ("Evolution", "PStack")]:
        # The original Beta rejects any install path containing its product name.
        prefix = "upgrade test " if args.previous else "pstack-evolution-test "
        with tempfile.TemporaryDirectory(prefix=prefix) as tmp:
            exercise(Path(tmp), args.kits.resolve(), order, args.previous.resolve() if args.previous else None)
