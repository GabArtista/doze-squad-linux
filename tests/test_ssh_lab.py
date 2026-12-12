"""Integration checks for the explicitly consented, loopback-only SSH lab."""
from __future__ import annotations

import json
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

REPO = Path(__file__).resolve().parents[1]
SCRIPT = REPO / "scripts" / "ssh_lab.py"


@unittest.skipUnless(all(shutil.which(tool) for tool in ("ssh", "sshd", "ssh-keygen")), "OpenSSH tools required")
class SshLabTests(unittest.TestCase):
    def test_refusal_stops_before_creating_or_starting_lab(self) -> None:
        result = subprocess.run(
            [sys.executable, str(SCRIPT)], input="RECUSAR\n", text=True,
            capture_output=True, timeout=10, check=False,
        )
        self.assertEqual(result.returncode, 2, result.stderr)
        self.assertIn("Cancelado antes de criar arquivos", result.stdout)
        self.assertNotIn("Identidade de host fixada", result.stdout)

    def test_tool_paths_ignore_caller_path_and_subprocess_environment_is_minimal(self) -> None:
        from scripts.ssh_lab import clean_environment, required_tool

        with patch.dict(os.environ, {"PATH": "/tmp/untrusted", "SSH_AUTH_SOCK": "/tmp/agent",
                                     "HTTP_PROXY": "http://invalid", "PYTHONPATH": "/tmp"}):
            self.assertEqual(required_tool("ssh"), "/usr/bin/ssh")
            self.assertEqual(required_tool("sshd"), "/usr/sbin/sshd")
            env = clean_environment(Path("/tmp/lab"))
        self.assertEqual(set(env), {"PATH", "HOME", "TMPDIR", "LC_ALL"})
        self.assertEqual(env["PATH"], "/usr/bin:/usr/sbin")

    def test_consented_ssh_service_provision_monitor_and_restore(self) -> None:
        with tempfile.TemporaryDirectory(prefix="ssh lab ;' ") as temp_parent:
            env = os.environ.copy()
            env["TMPDIR"] = temp_parent
            self._run_consented_lab(env)

    def _run_consented_lab(self, env: dict[str, str]) -> None:
        result = subprocess.run(
            [sys.executable, str(SCRIPT)], input="APLICAR NO LAB SSH LOCAL\n", text=True,
            capture_output=True, timeout=35, check=False, env=env,
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("Identidade de host fixada", result.stdout)
        payload_start = result.stdout.rfind("\n{")
        self.assertGreaterEqual(payload_start, 0, result.stdout)
        report = json.loads(result.stdout[payload_start + 1 :])
        self.assertTrue(report["host_key_pinned"])
        self.assertTrue(report["same_content_after_second_apply"])
        self.assertTrue(report["service"]["started"])
        self.assertTrue(report["verify"]["functional"])
        self.assertEqual(report["monitor"]["state"], "up")
        self.assertEqual(report["synthetic_failure"]["monitor"]["state"], "down")
        self.assertTrue(report["restore"]["restored"])
        self.assertTrue(report["restore"]["http_recovered"])
        self.assertTrue(report["post_restore_verify"]["functional"])
        self.assertTrue(report["process_cleanup"]["stopped"])
        port = report["service"]["port"]
        with socket.socket() as sock:
            sock.settimeout(0.2)
            self.assertNotEqual(sock.connect_ex(("127.0.0.1", port)), 0, "lab HTTP process remained after cleanup")


if __name__ == "__main__":
    unittest.main()
