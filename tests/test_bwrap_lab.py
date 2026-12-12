"""Validation of the bwrap isolation gate and consent boundaries."""
from __future__ import annotations

import json
import shutil
import subprocess
import sys
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
SCRIPT = REPO / "scripts" / "bwrap_lab.py"


@unittest.skipUnless(shutil.which("bwrap"), "bubblewrap required")
class BwrapLabTests(unittest.TestCase):
    def test_preflight_proves_namespaces_without_service_writes(self) -> None:
        result = subprocess.run(
            [sys.executable, str(SCRIPT), "--preflight-only"], text=True,
            capture_output=True, timeout=20, check=False,
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        report = json.loads(result.stdout.splitlines()[1])
        self.assertTrue(report["ok"])
        self.assertTrue(report["user_namespace_isolated"])
        self.assertEqual(int(report["cap_eff"], 16), 0)
        self.assertIsNotNone(report["cap_bnd"])
        self.assertFalse(report["home_visible"])
        self.assertFalse(report["root_home_visible"])
        self.assertEqual(report["interfaces"], ["lo"])
        self.assertIn("/usr", report["read_only_mounts"])
        self.assertIn("/lib", report["read_only_mounts"])
        self.assertIn("/lib64", report["read_only_mounts"])
        self.assertIn("/sandbox/ssh_lab.py", report["read_only_mounts"])
        self.assertTrue(report["tmpfs_tmp"])
        self.assertTrue(report["usr_local_masked"])
        self.assertTrue(report["usr_local_empty"])
        self.assertIn("nenhum arquivo de serviço", result.stdout)

    def test_first_consent_alone_does_not_start_ssh(self) -> None:
        result = subprocess.run(
            [sys.executable, str(SCRIPT)], input="AUTORIZAR LAB BWRAP ISOLADO\nRECUSAR APLICAÇÃO\n", text=True,
            capture_output=True, timeout=20, check=False,
        )
        self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
        self.assertIn("Cancelado antes de iniciar", result.stdout)
        self.assertNotIn("Identidade de host fixada", result.stdout)

    def test_two_consents_run_ssh_http_restore_and_cleanup_inside_sandbox(self) -> None:
        result = subprocess.run(
            [sys.executable, str(SCRIPT)],
            input="AUTORIZAR LAB BWRAP ISOLADO\nAPLICAR NO LAB SSH LOCAL\n", text=True,
            capture_output=True, timeout=70, check=False,
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn('"interfaces": ["lo"]', result.stdout)
        start = result.stdout.rfind("\n{")
        self.assertGreaterEqual(start, 0, result.stdout)
        report = json.loads(result.stdout[start + 1 :])
        self.assertTrue(report["host_key_pinned"])
        self.assertTrue(report["same_content_after_second_apply"])
        self.assertTrue(report["verify"]["functional"])
        self.assertEqual(report["monitor"]["state"], "up")
        self.assertEqual(report["synthetic_failure"]["monitor"]["state"], "down")
        self.assertTrue(report["restore"]["http_recovered"])
        self.assertTrue(report["post_restore_verify"]["functional"])
        self.assertTrue(report["process_cleanup"]["stopped"])


if __name__ == "__main__":
    unittest.main()
