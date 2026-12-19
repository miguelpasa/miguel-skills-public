"""Offline tests for install.py."""

import contextlib
import importlib.util
import io
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("install_script", ROOT / "install.py")
install_script = importlib.util.module_from_spec(spec)
spec.loader.exec_module(install_script)


class InstallTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name)
        self.home = self.base / "home"
        self.home.mkdir()

    def run_cli(self, *args, env=None):
        buf = io.StringIO()
        patch = mock.patch.dict(os.environ, env or {}, clear=False)
        with patch, contextlib.redirect_stdout(buf), contextlib.redirect_stderr(buf):
            code = install_script.main(list(args))
        return code, buf.getvalue()

    def test_default_excludes_hello_world_and_add_skill(self):
        target = self.base / "custom"
        code, out = self.run_cli("--target", str(target))
        self.assertEqual(code, 0, out)
        self.assertFalse((target / "hello-world").exists())
        self.assertFalse((target / "add-skill").exists())
        self.assertTrue((target / "code-review/SKILL.md").is_file())
        self.assertTrue((target / "code-review" / install_script.MARKER).is_file())

    def test_include_examples_installs_all(self):
        target = self.base / "custom"
        code, out = self.run_cli("--target", str(target), "--include-examples")
        self.assertEqual(code, 0, out)
        self.assertTrue((target / "hello-world/SKILL.md").is_file())
        self.assertTrue((target / "add-skill/SKILL.md").is_file())

    def test_only_and_exclude_flags(self):
        target = self.base / "custom"
        code, out = self.run_cli("--target", str(target), "--only", "code-review", "hello-world")
        self.assertEqual(code, 0, out)
        self.assertEqual(sorted(p.name for p in target.iterdir()), ["code-review", "hello-world"])

        target2 = self.base / "custom2"
        code, out = self.run_cli("--target", str(target2), "--exclude", "code-review")
        self.assertEqual(code, 0, out)
        self.assertFalse((target2 / "code-review").exists())
        self.assertTrue((target2 / "build-mcp").is_dir())

    def test_home_override_and_new_harnesses(self):
        code, out = self.run_cli(
            "agents", "cursor", "codex", "openclaw",
            "--home", str(self.home), "--only", "code-review",
        )
        self.assertEqual(code, 0, out)
        for rel in (".agents/skills", ".cursor/skills", ".codex/skills", ".openclaw/skills"):
            self.assertTrue((self.home / rel / "code-review/SKILL.md").is_file())

    def test_copilot_respects_copilot_home(self):
        custom_copilot = self.base / "my-copilot"
        code, out = self.run_cli(
            "copilot", "--home", str(self.home), "--only", "code-review",
            env={"COPILOT_HOME": str(custom_copilot)},
        )
        self.assertEqual(code, 0, out)
        self.assertTrue((custom_copilot / "skills/code-review/SKILL.md").is_file())
        self.assertFalse((self.home / ".copilot/skills/code-review").exists())

    def test_protects_third_party_skill_and_uninstalls_only_ours(self):
        target = self.base / "custom"
        foreign = target / "code-review"
        foreign.mkdir(parents=True)
        (foreign / "SKILL.md").write_text("foreign", encoding="utf-8")

        code, out = self.run_cli("--target", str(target), "--only", "code-review", "build-mcp")
        self.assertEqual(code, 0, out)
        self.assertIn("skipped", out)
        self.assertEqual((foreign / "SKILL.md").read_text(encoding="utf-8"), "foreign")
        self.assertTrue((target / "build-mcp").is_dir())

        code, out = self.run_cli("--target", str(target), "--uninstall")
        self.assertEqual(code, 0, out)
        self.assertTrue(foreign.is_dir())
        self.assertFalse((target / "build-mcp").exists())

    def test_prune_removes_stale_ours_only(self):
        target = self.base / "custom"
        stale = target / "deleted-old-skill"
        stale.mkdir(parents=True)
        (stale / install_script.MARKER).write_text(f"{ROOT}\n", encoding="utf-8")
        other = target / "other-users-skill"
        other.mkdir(parents=True)

        code, out = self.run_cli("--target", str(target), "--only", "code-review", "--prune")
        self.assertEqual(code, 0, out)
        self.assertFalse(stale.exists())
        self.assertTrue(other.is_dir())
        self.assertIn("pruned", out)

    def test_dry_run_writes_nothing(self):
        target = self.base / "never-created"
        code, out = self.run_cli("--target", str(target), "--dry-run", "--only", "code-review")
        self.assertEqual(code, 0, out)
        self.assertIn("would copy", out)
        self.assertFalse(target.exists())

    def test_symlink_oserror_gives_actionable_windows_message(self):
        target = self.base / "custom"
        with mock.patch.object(Path, "symlink_to", side_effect=OSError(1314, "privilege not held")):
            code, out = self.run_cli("--target", str(target), "--link", "--only", "code-review")
        self.assertEqual(code, 1)
        self.assertIn("Developer Mode", out)
        self.assertIn("without --link", out)

    def test_atomic_copy_preserves_existing_on_failure(self):
        target = self.base / "custom"
        dest = target / "code-review"
        self.run_cli("--target", str(target), "--only", "code-review")
        marker = dest / install_script.MARKER
        self.assertTrue(marker.is_file())
        with mock.patch.object(install_script.shutil, "copytree", side_effect=RuntimeError("boom")):
            with self.assertRaises(RuntimeError):
                install_script.install(ROOT / "code-review", dest, link=False)
        self.assertTrue((dest / "SKILL.md").is_file())
        self.assertTrue(marker.is_file())


if __name__ == "__main__":
    unittest.main()
