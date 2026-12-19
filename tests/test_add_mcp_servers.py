"""Offline tests for load-animation-mcps/scripts/add_mcp_servers.py."""

import contextlib
import importlib.util
import io
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "load-animation-mcps/scripts/add_mcp_servers.py"

sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("add_mcp_servers", SCRIPT)
add_mcp_servers = importlib.util.module_from_spec(spec)
spec.loader.exec_module(add_mcp_servers)


class AddMcpServersTest(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.home = Path(temporary.name)
        env = {
            "HOME": str(self.home),
            "USERPROFILE": str(self.home),
            "APPDATA": str(self.home / "AppData/Roaming"),
            "XDG_CONFIG_HOME": str(self.home / ".config"),
            "COPILOT_HOME": str(self.home / ".copilot"),
        }
        patcher = mock.patch.dict(os.environ, env, clear=False)
        patcher.start()
        self.addCleanup(patcher.stop)

    def run_cli(self, *args):
        output = io.StringIO()
        with mock.patch.object(sys, "argv", ["add_mcp_servers.py", *args]):
            with contextlib.redirect_stdout(output), contextlib.redirect_stderr(output):
                add_mcp_servers.main()
        return output.getvalue()

    def test_default_installs_core_only_for_antigravity(self):
        out = self.run_cli("--harness", "antigravity")
        cfg = json.loads((self.home / ".gemini/config/mcp_config.json").read_text(encoding="utf-8"))
        self.assertEqual(sorted(cfg["mcpServers"]), ["browser-tools", "context7", "playwright"])
        self.assertIn("Added:   playwright, browser-tools, context7", out)

    def test_all_flag_adds_extras_and_uses_antigravity_url(self):
        with mock.patch.dict(os.environ, {"GITHUB_PERSONAL_ACCESS_TOKEN": "tok_test"}):
            self.run_cli("--harness", "antigravity", "--all")
        cfg = json.loads((self.home / ".gemini/config/mcp_config.json").read_text(encoding="utf-8"))
        self.assertEqual(
            sorted(cfg["mcpServers"]),
            ["browser-tools", "context7", "fetch", "github", "memory", "playwright"],
        )
        self.assertEqual(cfg["mcpServers"]["github"]["url"], add_mcp_servers.GITHUB_URL)
        self.assertNotIn("serverUrl", cfg["mcpServers"]["github"])

    def test_claude_uses_env_var_reference_when_no_token_entered(self):
        with mock.patch.dict(os.environ, {"GITHUB_PERSONAL_ACCESS_TOKEN": ""}):
            out = self.run_cli("--harness", "claude", "--all")
        cfg = json.loads((self.home / ".claude.json").read_text(encoding="utf-8"))
        self.assertEqual(
            cfg["mcpServers"]["github"]["headers"]["Authorization"],
            "Bearer ${GITHUB_PERSONAL_ACCESS_TOKEN}",
        )
        self.assertIn("${GITHUB_PERSONAL_ACCESS_TOKEN}", out)

    def test_legacy_fetch_and_github_are_healed_even_without_all(self):
        path = self.home / ".copilot/mcp-config.json"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps({
            "mcpServers": {
                "fetch": {"command": "npx", "args": add_mcp_servers.OLD_FETCH_ARGS},
                "github": {
                    "command": "npx",
                    "args": add_mcp_servers.OLD_GITHUB_ARGS,
                    "env": {"GITHUB_PERSONAL_ACCESS_TOKEN": "old_tok"},
                },
            }
        }), encoding="utf-8")
        out = self.run_cli("--harness", "copilot")
        cfg = json.loads(path.read_text(encoding="utf-8"))
        self.assertEqual(cfg["mcpServers"]["fetch"]["command"], "uvx")
        self.assertEqual(cfg["mcpServers"]["github"]["url"], add_mcp_servers.GITHUB_URL)
        self.assertNotIn("memory", cfg["mcpServers"])
        self.assertIn("Updated: fetch, github", out)

    def test_hermes_core_omits_extras_and_writes_nothing(self):
        out = self.run_cli("--harness", "hermes")
        self.assertIn("playwright:", out)
        self.assertNotIn("github:", out)
        self.assertIn("/reload-mcp", out)
        self.assertFalse((self.home / ".hermes/config.yaml").exists())

    def test_claude_never_writes_env_token_literally_by_default(self):
        with mock.patch.dict(os.environ, {"GITHUB_PERSONAL_ACCESS_TOKEN": "ghp_secret_value"}):
            out = self.run_cli("--harness", "claude", "--all")
        cfg = json.loads((self.home / ".claude.json").read_text(encoding="utf-8"))
        self.assertEqual(
            cfg["mcpServers"]["github"]["headers"]["Authorization"],
            "Bearer ${GITHUB_PERSONAL_ACCESS_TOKEN}",
        )
        self.assertNotIn("ghp_secret_value", json.dumps(cfg))
        self.assertIn("${GITHUB_PERSONAL_ACCESS_TOKEN}", out)

    def test_vscode_uses_prompt_string_input(self):
        self.run_cli("--harness", "vscode", "--all")
        cfg = json.loads((self.home / "AppData/Roaming/Code/User/mcp.json").read_text(encoding="utf-8"))
        self.assertEqual(cfg["servers"]["github"]["headers"]["Authorization"], "Bearer ${input:github-token}")
        self.assertEqual(cfg["inputs"][0]["id"], "github-token")

    def test_dry_run_upgrade_remove_and_backup(self):
        self.run_cli("--harness", "antigravity", "--dry-run")
        cfg_path = self.home / ".gemini/config/mcp_config.json"
        self.assertFalse(cfg_path.exists())

        self.run_cli("--harness", "antigravity", "--all")
        cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
        self.assertIn("MEMORY_FILE_PATH", cfg["mcpServers"]["memory"]["env"])
        cfg["mcpServers"]["playwright"]["args"] = ["-y", "@playwright/mcp@0.0.1"]
        cfg_path.write_text(json.dumps(cfg), encoding="utf-8")

        out = self.run_cli("--harness", "antigravity", "--upgrade")
        self.assertIn("Updated: playwright", out)
        self.assertTrue(cfg_path.with_name("mcp_config.json.bak").is_file())
        updated = json.loads(cfg_path.read_text(encoding="utf-8"))
        self.assertEqual(updated["mcpServers"]["playwright"]["args"], ["-y", "@playwright/mcp@0.0.88"])

        out = self.run_cli("--harness", "antigravity", "--remove")
        self.assertIn("Removed:", out)
        after = json.loads(cfg_path.read_text(encoding="utf-8"))
        self.assertEqual(after["mcpServers"], {})

    def test_null_mcp_servers_handled_safely(self):
        cfg_path = self.home / ".gemini/config/mcp_config.json"
        cfg_path.parent.mkdir(parents=True, exist_ok=True)
        cfg_path.write_text('{"mcpServers": null}', encoding="utf-8")
        self.run_cli("--harness", "antigravity")
        cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
        self.assertIn("playwright", cfg["mcpServers"])

    def test_windows_cmd_wrapping(self):
        self.run_cli("--harness", "antigravity", "--windows-cmd")
        cfg = json.loads((self.home / ".gemini/config/mcp_config.json").read_text(encoding="utf-8"))
        self.assertEqual(cfg["mcpServers"]["playwright"]["command"], "cmd")
        self.assertEqual(cfg["mcpServers"]["playwright"]["args"][:2], ["/c", "npx"])

    def test_hermes_all_includes_memory_env_and_github(self):
        out = self.run_cli("--harness", "hermes", "--all")
        self.assertIn("MEMORY_FILE_PATH", out)
        self.assertIn("github:", out)


if __name__ == "__main__":
    unittest.main()
