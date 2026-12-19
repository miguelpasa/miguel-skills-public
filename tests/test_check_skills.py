"""Tests for skill-check/scripts/check_skills.py. No network, no dependencies.

Run from the repo root: python3 -m unittest discover tests
"""

import contextlib
import importlib.util
import io
import json
import shutil
import sys
import tempfile
import unittest
import urllib.error
import zipfile
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "skill-check/scripts/check_skills.py"

sys.dont_write_bytecode = True  # keep __pycache__ out of the skill folder
spec = importlib.util.spec_from_file_location("check_skills", SCRIPT)
check_skills = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check_skills)

HEADER = "---\nname: {name}\ndescription: Use when testing.\n---\n"


class Case(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)

    def write(self, relative, text, newline="\n"):
        path = self.root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8", newline=newline)
        return path

    def skill(self, name="demo", body="Body.\n", header=None):
        header = HEADER.format(name=name) if header is None else header
        self.write(f"{name}/SKILL.md", header + body)
        return self.root / name

    def run_check(self, *flags):
        output = io.StringIO()
        argv = ["check_skills.py", str(self.root), *flags]
        with mock.patch.object(sys, "argv", argv):
            with contextlib.redirect_stdout(output), contextlib.redirect_stderr(output):
                code = check_skills.main()
        return code, output.getvalue()

    def assertClean(self, *flags):
        code, output = self.run_check(*flags)
        self.assertEqual(code, 0, output)
        self.assertIn("0 errors, 0 warnings", output)

    def assertFinding(self, level, text, *flags):
        code, output = self.run_check(*flags)
        lines = [line for line in output.splitlines() if line.strip().startswith(level)]
        self.assertTrue(any(text in line for line in lines), output)
        self.assertEqual(code, 1 if "ERROR " in output else 0, output)


class Header(Case):
    def header(self, *lines, folder="demo"):
        self.skill(folder, header="---\n" + "\n".join(lines) + "\n---\n")

    def test_valid_skill_is_clean(self):
        self.skill()
        self.assertClean()

    def test_folded_description_is_read(self):
        self.header("name: demo", "description: >-", "  Use when testing", "  folded text.")
        self.assertClean()

    def test_missing_frontmatter(self):
        self.skill(header="# Demo\n")
        self.assertFinding("ERROR", "no frontmatter")

    def test_bad_name(self):
        self.header("name: Bad Name", "description: Use when testing.")
        self.assertFinding("ERROR", "kebab-case")

    def test_name_too_long(self):
        self.skill("a" * 65)
        self.assertFinding("ERROR", "64 characters at most")

    def test_name_differs_from_folder(self):
        self.header("name: other", "description: Use when testing.")
        self.assertFinding("ERROR", "differs from folder")

    def test_missing_description(self):
        self.header("name: demo")
        self.assertFinding("ERROR", "missing description")

    def test_long_description(self):
        self.header("name: demo", "description: Use when " + "x" * 1100)
        self.assertFinding("ERROR", "limit 1024")

    def test_angle_brackets(self):
        self.header("name: demo", "description: Use when <thing> happens.")
        self.assertFinding("ERROR", "angle brackets")

    def test_description_without_a_trigger(self):
        self.header("name: demo", "description: Does things.")
        self.assertFinding("WARN", "when to use")

    def test_unknown_key(self):
        self.header("name: demo", "description: Use when testing.", "model: x")
        self.assertFinding("WARN", "unexpected frontmatter key 'model'")


class Contents(Case):
    def test_secret_is_an_error_even_when_ignored_and_is_not_printed(self):
        token = "ghp_" + "a1" * 18
        self.skill(body=f"{token}  # skill-check: ignore\n")
        self.assertFinding("ERROR", "secret")
        self.assertNotIn(token, self.run_check()[1])

    def test_private_key(self):
        self.skill(body="-----BEGIN RSA " + "PRIVATE KEY-----\n")
        self.assertFinding("ERROR", "private key")

    def test_long_slug_is_not_a_secret(self):
        self.skill(body="See task-runner-with-a-very-long-descriptive-slug-name.\n")
        self.assertClean()

    def test_home_path(self):
        self.skill(body="Open /Users/" + "someone/project\n")
        self.assertFinding("WARN", "home directory")

    def test_home_in_a_url_is_not_a_home_path(self):
        self.skill(body="See https://example.com/home/page\n")
        self.assertClean()

    def test_ignore_comment(self):
        self.skill(body="/Users/" + "someone  # skill-check: ignore\n")
        self.assertClean()

    def test_missing_reference(self):
        self.skill(body="Read `references/nope.md`.\n")
        self.assertFinding("ERROR", "missing file 'references/nope.md'")

    def test_present_reference(self):
        self.skill(body="Read [this](references/yes.md).\n")
        self.write("demo/references/yes.md", "ok\n")
        self.assertClean()

    def test_missing_reference_in_command_and_fence(self):
        self.skill(body="Run `python3 scripts/nope.py --flag`.\n")
        self.assertFinding("ERROR", "missing file 'scripts/nope.py'")

        self.skill(body="```bash\npython3 scripts/nope2.py --flag\n```\n")
        self.assertFinding("ERROR", "missing file 'scripts/nope2.py'")

        self.skill(body="See `other-skill/references/nope.md`.\n")
        self.assertClean()


class Packages(Case):
    def lookups(self, body):
        """The packages the checker would look up for a skill with this body."""
        self.skill(body=body)
        with mock.patch.object(check_skills, "lookup", return_value=None) as lookup:
            self.run_check("--online")
        return sorted(call.args for call in lookup.call_args_list)

    def test_finds_npm_packages(self):
        body = 'Run `npx -y @scope/a@latest`.\n"args": ["-y", "b"]\n'
        self.assertEqual(self.lookups(body), [("npm", "@scope/a"), ("npm", "b")])

    def test_finds_pypi_packages(self):
        body = '`uvx one`\n```\nuvx two\n$ uvx three\n```\n"command": "uvx", "args": ["four"]\n'
        found = [name for _, name in self.lookups(body)]
        self.assertEqual(found, ["four", "one", "three", "two"])

    def test_prose_about_uvx_is_not_a_package(self):
        self.assertEqual(self.lookups("You must install uvx first.\n"), [])

    def test_offline_makes_no_requests(self):
        self.skill(body="`npx -y a`\n")
        with mock.patch.object(check_skills, "lookup") as lookup:
            self.run_check()
        lookup.assert_not_called()

    def respond(self, result):
        side = result if isinstance(result, Exception) else None
        body = None if side else io.BytesIO(json.dumps(result).encode())
        return mock.patch("urllib.request.urlopen", side_effect=side, return_value=body)

    def test_lookup_results(self):
        missing = urllib.error.HTTPError("u", 404, "no", {}, None)
        busy = urllib.error.HTTPError("u", 503, "busy", {}, None)
        cases = [
            ({}, None),
            ({"deprecated": "old"}, "error"),
            (missing, "error"),
            (busy, "warn"),
            (urllib.error.URLError("offline"), "warn"),
        ]
        for result, level in cases:
            with self.subTest(level=level, result=result), self.respond(result):
                found = check_skills.lookup("npm", "a")
                self.assertEqual(found and found[0], level)


class Packaging(Case):
    def test_build_then_current(self):
        skill = self.skill()
        self.write("demo/scripts/run.py", "pass\n")
        self.write("demo/.env", "hidden\n")
        self.assertClean("--package")
        with zipfile.ZipFile(self.root / "demo.skill") as archive:
            self.assertEqual(archive.namelist(), ["demo/SKILL.md", "demo/scripts/run.py"])
        self.assertEqual(check_skills.package_state(skill)[1], "current")

    def test_same_content_gives_same_bytes(self):
        skill = self.skill()
        self.run_check("--package")
        first = (self.root / "demo.skill").read_bytes()
        (skill / "SKILL.md").touch()
        (self.root / "demo.skill").unlink()
        self.run_check("--package")
        self.assertEqual((self.root / "demo.skill").read_bytes(), first)

    def test_stale_package_is_reported_then_rebuilt(self):
        skill = self.skill()
        self.run_check("--package")
        self.write("demo/SKILL.md", HEADER.format(name="demo") + "Changed.\n")
        self.assertFinding("ERROR", "stale")
        self.assertClean("--package")
        self.assertEqual(check_skills.package_state(skill)[1], "current")

    def test_unreadable_package(self):
        self.skill()
        self.write("demo.skill", "not a zip")
        self.assertFinding("ERROR", "unreadable")

    def test_skill_with_errors_is_not_packaged(self):
        self.skill(body="Read `references/nope.md`.\n")
        self.assertFinding("ERROR", "not packaged", "--package")
        self.assertFalse((self.root / "demo.skill").exists())

    def test_orphan_package(self):
        self.skill()
        self.write("gone.skill", "x")
        self.assertFinding("WARN", "no source folder")

    def test_crlf_on_disk_matches_lf_package(self):
        skill = self.skill()
        self.run_check("--package")
        first = (self.root / "demo.skill").read_bytes()
        self.write("demo/SKILL.md", HEADER.format(name="demo") + "Body.\n", newline="\r\n")
        self.assertEqual(check_skills.package_state(skill)[1], "current")
        self.assertClean()
        self.assertEqual((self.root / "demo.skill").read_bytes(), first)

    def test_missing_package_in_packaged_collection(self):
        self.skill("one")
        self.write("install.py", "")
        self.write("README.md", "| `one` | x |\n| `two` | y |\n")
        self.run_check("--package")
        self.skill("two")
        self.assertFinding("ERROR", "package is missing")


class Collection(Case):
    def collection(self, *rows):
        self.skill()
        self.write("install.py", "")
        self.write("README.md", "".join(f"| `{row}` | x |\n" for row in rows))

    def test_readme_in_step(self):
        self.collection("demo")
        self.assertClean()

    def test_skill_missing_from_readme(self):
        self.collection()
        self.assertFinding("ERROR", "no table row for skill 'demo'")

    def test_readme_lists_a_missing_skill(self):
        self.collection("demo", "ghost")
        self.assertFinding("ERROR", "'ghost', which has no folder")

    def test_no_skills_found(self):
        code, output = self.run_check()
        self.assertEqual(code, 2, output)

    def test_this_repo_passes(self):
        copy = self.root / "repo"
        shutil.copytree(ROOT, copy, ignore=shutil.ignore_patterns(".git", "__pycache__"))
        self.root = copy
        self.assertClean()

    def test_non_utf8_file_warns_and_still_scans_secrets(self):
        token = "gho_" + "b2" * 18
        self.skill()
        (self.root / "demo/bad.txt").write_bytes(b"\xff\xfe" + f"\n{token}\n".encode())
        code, output = self.run_check()
        self.assertEqual(code, 1, output)
        self.assertIn("not valid UTF-8", output)
        self.assertIn("secret", output)
        self.assertNotIn(token, output)

    def test_broadened_secret_patterns(self):
        for prefix, tail in (
            ("glpat-", "a" * 22),
            ("xoxb-", "1234567890-abc"),
            ("AIza", "0" * 35),
            ("sk_live_", "9" * 24),
        ):
            with self.subTest(prefix=prefix):
                self.skill(body=f"{prefix}{tail}\n")
                self.assertFinding("ERROR", "secret")

    def test_pinned_npm_and_multiline_uvx(self):
        body = (
            'Run `npx -y @scope/pkg@1.2.3` and `npx plain@2.0.0`.\n'
            '{\n  "command": "uvx",\n  "args": ["demo-pkg==2026.1.1"]\n}\n'
        )
        self.skill(body=body)
        with mock.patch.object(check_skills, "lookup", return_value=None) as lookup:
            self.run_check("--online")
        found = sorted(call.args for call in lookup.call_args_list)
        self.assertEqual(
            found,
            [("PyPI", "demo-pkg==2026.1.1"), ("npm", "@scope/pkg@1.2.3"), ("npm", "plain@2.0.0")],
        )

    def test_single_skill_folder_prints_name_not_dot(self):
        skill = self.skill("solo")
        output = io.StringIO()
        with mock.patch.object(sys, "argv", ["check_skills.py", str(skill)]):
            with contextlib.redirect_stdout(output):
                code = check_skills.main()
        self.assertEqual(code, 0, output.getvalue())
        self.assertTrue(output.getvalue().startswith("solo"), output.getvalue())

    def test_nested_fence_and_asymmetric_quotes(self):
        header = '---\nname: demo\ndescription: Use when user says "hi"\n---\n'
        body = "````md\n```bash\npython3 scripts/missing.py\n```\n````\n"
        self.skill(header=header, body=body)
        meta = check_skills.frontmatter(header + body)
        self.assertEqual(meta["description"], 'Use when user says "hi"')
        self.assertFinding("ERROR", "missing file 'scripts/missing.py'")

    def test_script_executable_bit_in_package(self):
        self.skill()
        self.write("demo/scripts/run.py", "print(1)\n")
        self.assertClean("--package")
        with zipfile.ZipFile(self.root / "demo.skill") as zf:
            attrs = {i.filename: (i.external_attr >> 16) & 0o777 for i in zf.infolist()}
        self.assertEqual(attrs["demo/scripts/run.py"], 0o755)
        self.assertEqual(attrs["demo/SKILL.md"], 0o644)

    def test_dry_run_and_json_output(self):
        self.skill()
        code, out = self.run_check("--package", "--dry-run", "--json")
        self.assertEqual(code, 0, out)
        payload = json.loads(out)
        self.assertEqual(payload["skill_count"], 1)
        self.assertEqual(payload["errors"], 0)
        self.assertFalse((self.root / "demo.skill").exists())

    def test_scoped_readme_skill_table_ignores_other_tables(self):
        self.skill("demo")
        self.write("install.py", "")
        self.write(
            "README.md",
            "| Skill | What it does |\n|---|---|\n| `demo` | ok |\n\n"
            "| Tool | Notes |\n|---|---|\n| `not-a-skill` | info |\n",
        )
        self.assertClean()

    def test_oversized_skill_md_warns(self):
        self.skill(body="Line.\n" * 305)
        self.assertFinding("WARN", "300")


if __name__ == "__main__":
    unittest.main()
