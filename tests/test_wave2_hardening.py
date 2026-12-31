"""Wave 2 backend security, performance & runtime regression tests."""
import io
import os
import unittest
from pathlib import Path
from unittest.mock import patch

from openpyxl import load_workbook

ROOT = Path(__file__).resolve().parents[1]


class Wave2HardeningTests(unittest.TestCase):
    def test_geo_batch_is_disabled_by_default_in_airgapped_mode(self):
        from app import intel

        env = {k: v for k, v in os.environ.items() if k != "ARBITER_ALLOW_EXTERNAL_GEO"}
        with patch.dict(os.environ, env, clear=True), patch.object(intel, "_open_url") as opener:
            res = intel.query_geo_batch(["203.0.113.10"])
            self.assertEqual(res, {})
            opener.assert_not_called()

    def test_xlsx_write_only_export_is_valid_and_neutralizes_formulas(self):
        from app.exports import generate_xlsx_workbook

        alerts = [
            {
                "id": 1,
                "alert_id": "a-1",
                "timestamp": "2026-01-01T10:00:00Z",
                "tenant": "tenant-lab",
                "agent_name": "web-app-01",
                "rule_id": "31104",
                "rule_level": 12,
                "description": "=cmd|' /C calc'!A0",
                "source_ip": "198.51.100.42",
                "hit_count": 3,
                "full_log": "synthetic log line",
            }
        ]
        buf = generate_xlsx_workbook(alerts)
        self.assertIsInstance(buf, io.BytesIO)
        wb = load_workbook(buf)
        ws = wb.active
        self.assertEqual(ws.title, "Wazuh Alerts Triage")
        self.assertGreaterEqual(ws.max_row, 2)
        row_values = [cell.value for cell in ws[2]]
        # Formula injection must be neutralized with leading apostrophe
        self.assertTrue(any(isinstance(v, str) and v.startswith("'=cmd|") for v in row_values))

    def test_dockerfile_compose_and_start_sh_hardening(self):
        dockerfile = (ROOT / "Dockerfile").read_text(encoding="utf-8")
        compose = (ROOT / "compose.yaml").read_text(encoding="utf-8")
        start_sh = (ROOT / "start.sh").read_text(encoding="utf-8")

        self.assertIn("USER arbiter", dockerfile)
        self.assertIn("http://127.0.0.1:8000/health", dockerfile)
        self.assertNotIn("COPY scripts/", dockerfile)
        self.assertIn("no-new-privileges:true", compose)
        self.assertIn("mem_limit:", compose)
        self.assertIn("network_mode: host", compose)
        self.assertIn("ARBITER_RELOAD", start_sh)


if __name__ == "__main__":
    unittest.main()
