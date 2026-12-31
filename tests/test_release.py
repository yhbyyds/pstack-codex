"""Source-only checks. No real user home or network access required."""
import hashlib
import json
from pathlib import Path
import runpy
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
SETUP = runpy.run_path(str(ROOT / "installer/setup.py"))
SKILLS = ROOT / "skills"


class TestRelease(unittest.TestCase):
    def test_inventory(self):
        self.assertEqual(len(list(SKILLS.rglob("SKILL.md"))), 62)
        self.assertEqual(len(list((ROOT / "agents").glob("*.toml"))), 2)
        scripts = SKILLS / "pstack-codex/poteto-mode/scripts"
        raw = (scripts / "routes.json").read_bytes()
        routes = json.loads(raw)["routes"]
        self.assertEqual(len(routes), 22)
        for item in routes:
            self.assertTrue((scripts.parent / "playbooks" / (item["name"] + ".md")).is_file())
        self.assertIn(hashlib.sha256(raw).hexdigest(), (ROOT / "hooks/skills_watch.py").read_text("utf8"))

    def test_override_without_config(self):
        with tempfile.TemporaryDirectory() as folder:
            h = Path(folder).resolve()
            (h / "AGENTS.override.md").write_text("Keep my rules", "utf8")
            with self.assertRaises(ValueError):
                SETUP["config_preflight"](h)

    def test_merge_preserves_unrelated(self):
        foreign = {"hooks": [{"type": "command", "command": "echo old"}]}
        obj = {"hooks": {"Stop": [foreign]}, "meta": "untouched"}
        merge = SETUP["merge_hooks"]
        spec = {"Stop": [{"type": "command", "command": "test memory_watch.py", "timeout": 5}]}
        raw = merge(json.dumps(obj).encode(), spec, True)
        with self.assertRaises(ValueError):
            merge(raw, spec, True)
        self.assertEqual(json.loads(merge(raw, spec, False)), obj)

    def test_conflicting_agent(self):
        with tempfile.TemporaryDirectory() as folder:
            h = Path(folder).resolve()
            (h / "config.toml").write_text('[agents.pstack_worker]\ndescription="existing"\n', "utf8")
            with self.assertRaises(ValueError):
                SETUP["config_preflight"](h)

    def test_fixture_rollback(self):
        with tempfile.TemporaryDirectory() as folder:
            h = Path(folder).resolve()
            old, new, fail = h / "AGENTS.md", h / "new.py", h / "hooks.json"
            old.write_bytes(b"before")
            tx = SETUP["transact"]
            original = tx.__globals__["replace"]
            def injected(path, data):
                if path == fail:
                    raise OSError("fixture write")
                return original(path, data)
            tx.__globals__["replace"] = injected
            try:
                with self.assertRaisesRegex(OSError, "fixture write"):
                    tx(h, {old: (b"before", b"after"), new: (None, b"new"), fail: (None, b"x")}, h / "backup")
            finally:
                tx.__globals__["replace"] = original
            self.assertEqual(old.read_bytes(), b"before")
            self.assertFalse(new.exists())
            self.assertFalse(fail.exists())

    def test_unsafe_json(self):
        with self.assertRaises(ValueError):
            SETUP["parse"](b'{"hooks":{},"hooks":{}}')


if __name__ == "__main__":
    unittest.main()
