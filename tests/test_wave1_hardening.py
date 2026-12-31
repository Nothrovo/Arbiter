"""Wave 1 backend security & reliability regression tests (pure unit mocks, no live DB)."""
import importlib.util
import os
import socket
import sys
import types
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

ROOT = Path(__file__).resolve().parents[1]


def _load_settings_module():
    exclusions = types.ModuleType("app.exclusions")
    exclusions.normalize_exclusions = lambda value: value
    secure = types.ModuleType("app.secure_store")
    secure.SecretStoreError = RuntimeError
    secure.decrypt_text = lambda v: v
    secure.encrypt_text = lambda v: v
    secure.is_encrypted = lambda v: False
    spec = importlib.util.spec_from_file_location("wave1_settings", ROOT / "app/settings.py")
    mod = importlib.util.module_from_spec(spec)
    with patch.dict(sys.modules, {"app.exclusions": exclusions, "app.secure_store": secure}):
        spec.loader.exec_module(mod)
    return mod


def _load_auth_module():
    secure = types.ModuleType("app.secure_store")
    secure.SecretStoreError = RuntimeError
    secure.decrypt_text = lambda v: v
    secure.encrypt_text = lambda v: v
    secure.is_encrypted = lambda v: False
    settings = types.ModuleType("app.settings")
    settings.load_document = lambda *a, **kw: None
    settings.save_document = lambda *a, **kw: None
    spec = importlib.util.spec_from_file_location("wave1_auth", ROOT / "app/auth.py")
    mod = importlib.util.module_from_spec(spec)
    with patch.dict(sys.modules, {"app.secure_store": secure, "app.settings": settings}):
        spec.loader.exec_module(mod)
    return mod


def _load_database_module():
    config = types.ModuleType("app.config")
    config.DATABASE_URL = "postgresql://synthetic:pw@local.invalid/test"
    config.REMOTE_DATABASE_URL = ""
    config.ACTIVE_DB_PROFILE = "local"
    driver = types.ModuleType("psycopg")
    driver.connect = MagicMock(side_effect=AssertionError("Network forbidden"))
    rows = types.ModuleType("psycopg.rows")
    rows.dict_row = object()
    spec = importlib.util.spec_from_file_location("wave1_database", ROOT / "app/database.py")
    mod = importlib.util.module_from_spec(spec)
    with patch.dict(sys.modules, {"app.config": config, "psycopg": driver, "psycopg.rows": rows}):
        spec.loader.exec_module(mod)
    return mod


class Wave1HardeningTests(unittest.TestCase):
    def test_ssrf_blocks_dotless_numeric_and_link_local_dns(self):
        settings = _load_settings_module()
        self.assertFalse(settings._is_local_or_lan_host("2852039166"))
        self.assertFalse(settings._is_local_or_lan_host("134744072"))
        self.assertFalse(settings._is_local_or_lan_host("0xa9fea9fe"))
        self.assertTrue(settings._is_local_or_lan_host("127.0.0.1"))
        self.assertTrue(settings._is_local_or_lan_host("10.20.100.49"))
        with self.assertRaises(ValueError):
            settings._reject_link_local_url("http://2852039166/latest/meta-data/")
        with self.assertRaises(ValueError):
            settings._reject_link_local_url("http://0xa9fea9fe/")
        fake_addr = [(socket.AF_INET, socket.SOCK_STREAM, 6, "", ("169.254.169.254", 80))]
        with patch.object(settings.socket, "getaddrinfo", return_value=fake_addr):
            with self.assertRaises(ValueError):
                settings._reject_link_local_url("http://metadata.example.invalid/")

    def test_default_admin_password_is_not_hardcoded_arbiter123(self):
        auth = _load_auth_module()
        env = {k: v for k, v in os.environ.items() if k != "ARBITER_ADMIN_PASSWORD"}
        with patch.dict(os.environ, env, clear=True):
            user, pw = auth._default_admin_credentials()
            self.assertEqual(user, "admin")
            self.assertNotEqual(pw, "arbiter123")
            self.assertGreaterEqual(len(pw), 20)

    def test_batch_ingest_exact_match_does_not_inflate_hit_count_and_caps_duplicates(self):
        db = _load_database_module()
        existing_exact = {
            "id": 1,
            "tenant": "TenantA",
            "alert_id": "aid-1",
            "wazuh_ids": ["wid-1"],
            "log_signature": "sig-1",
            "hit_count": 3,
            "first_seen": "2026-01-01T10:00:00Z",
            "last_seen": "2026-01-01T10:00:00Z",
            "duplicate_instances": [],
        }
        existing_sig = {
            "id": 2,
            "tenant": "TenantA",
            "alert_id": "aid-2",
            "wazuh_ids": ["wid-2"],
            "log_signature": "sig-2",
            "hit_count": 100,
            "first_seen": "2026-01-01T10:00:00Z",
            "last_seen": "2026-01-01T10:00:00Z",
            "duplicate_instances": [{"id": f"i-{i}"} for i in range(105)],
        }

        captured_updates = []

        class FakeConn:
            def execute(self, sql, params=()):
                res = MagicMock()
                if "wazuh_ids ?|" in sql:
                    res.fetchall.return_value = []
                else:
                    res.fetchall.return_value = [dict(existing_exact), dict(existing_sig)]
                return res

            def executemany(self, sql, seq):
                if "UPDATE wazuh.alerts" in sql:
                    captured_updates.extend(seq)

        conn = FakeConn()
        alerts = [
            {
                "alert_id": "aid-1",
                "wazuh_id": "wid-1",
                "tenant": "TenantA",
                "timestamp": "2026-01-01T09:00:00Z",  # older than existing last_seen
                "log_signature": "sig-1",
            },
            {
                "alert_id": "aid-new-sig",
                "wazuh_id": "wid-new-sig",
                "tenant": "TenantA",
                "timestamp": "2026-01-01T11:00:00Z",
                "log_signature": "sig-2",
            },
        ]
        ins, dup, fail = db.ingest_alerts_batch(conn, alerts)
        self.assertEqual((ins, dup, fail), (0, 2, 0))
        # Only sig-2 row should be dirty; aid-1 must NOT inflate hit_count or regress last_seen.
        self.assertEqual(len(captured_updates), 1)
        hit_count, _first, _last, _wids, dup_json, row_id = captured_updates[0]
        self.assertEqual(row_id, 2)
        self.assertEqual(hit_count, 101)
        import json
        self.assertEqual(len(json.loads(dup_json)), 100)


if __name__ == "__main__":
    unittest.main()
