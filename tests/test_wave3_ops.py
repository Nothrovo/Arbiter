"""Wave 3 operational reliability tests (graceful pull shutdown, request ID, PRODUCT.md)."""
import importlib.util
import sys
import threading
import types
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]


def _load_pull_jobs():
    core = types.ModuleType("app.core")
    core.normalize_alert = lambda x: x
    db = types.ModuleType("app.database")
    db.get_db = None
    db.ingest_alerts_batch = None
    db.ingest_alert_with_dedup = None
    settings = types.ModuleType("app.settings")
    settings._normalize_wazuh_timestamp = lambda v: v
    settings.wazuh_count = None
    settings.wazuh_search = None
    spec = importlib.util.spec_from_file_location("wave3_pull_jobs", ROOT / "app/pull_jobs.py")
    mod = importlib.util.module_from_spec(spec)
    with patch.dict(sys.modules, {"app.core": core, "app.database": db, "app.settings": settings}):
        spec.loader.exec_module(mod)
    return mod


class Wave3OpsTests(unittest.TestCase):
    def test_shutdown_all_jobs_signals_active_jobs_and_joins_threads(self):
        pull_jobs = _load_pull_jobs()

        stopped = threading.Event()
        cancel_evt = threading.Event()

        def worker():
            cancel_evt.wait(timeout=2.0)
            stopped.set()

        thr = threading.Thread(target=worker, daemon=True)
        thr.start()
        with pull_jobs._LOCK:
            pull_jobs._JOBS["wave3-test-job"] = {
                "id": "wave3-test-job",
                "status": "running",
                "cancel": cancel_evt,
                "_thread": thr,
            }
        try:
            count = pull_jobs.shutdown_all_jobs(timeout=2.0)
            self.assertEqual(count, 1)
            self.assertTrue(cancel_evt.is_set())
            self.assertTrue(stopped.is_set())
            self.assertFalse(thr.is_alive())
        finally:
            with pull_jobs._LOCK:
                pull_jobs._JOBS.pop("wave3-test-job", None)

    def test_product_md_reflects_current_routes_without_ai_triage(self):
        text = (ROOT / "PRODUCT.md").read_text(encoding="utf-8")
        self.assertNotIn("AI Triage", text)
        self.assertIn("Tentang", text)
        self.assertIn("Garnet", text)

    def test_main_wires_request_id_and_graceful_shutdown(self):
        src = (ROOT / "app/main.py").read_text(encoding="utf-8")
        self.assertIn("shutdown_all_jobs(", src)
        self.assertIn("X-Request-ID", src)
        self.assertIn("logging.getLogger(\"arbiter\")", src)


if __name__ == "__main__":
    unittest.main()
