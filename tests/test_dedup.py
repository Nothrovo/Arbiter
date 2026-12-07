import unittest
from app.core import normalize_alert
from app.parser import normalize_log_for_signature, build_log_signature


class DedupSafeguardTests(unittest.TestCase):
    def test_same_log_different_timestamps_produce_identical_signature(self):
        log_1 = '192.168.1.1 - - [20/Oct/2026:07:34:08 +0700] "GET /test.php HTTP/1.1" 200 123 "-" "curl"'
        log_2 = '192.168.1.1 - - [20/Oct/2026:08:45:12 +0700] "GET /test.php HTTP/1.1" 200 123 "-" "curl"'

        sig_1 = build_log_signature({"full_log": log_1, "rule": {"id": "100"}})
        sig_2 = build_log_signature({"full_log": log_2, "rule": {"id": "100"}})
        self.assertEqual(sig_1, sig_2)
        self.assertTrue(len(sig_1) == 24)

    def test_normalize_alert_safeguards_default_review_flag(self):
        alert = normalize_alert({
            "id": "wazuh-101",
            "timestamp": "2026-10-21T01:02:03Z",
            "agent": {"name": "app-server", "labels": {"tenant": "TenantX"}},
            "rule": {"id": "5710", "level": 10, "description": "SSH failed"},
            "full_log": "Oct 21 01:02:03 app-server sshd[123]: Failed password for root from 1.2.3.4"
        })
        self.assertEqual(alert["wazuh_id"], "wazuh-101")
        self.assertEqual(alert["tenant"], "TenantX")
        self.assertFalse(alert["is_reviewed"])
        self.assertEqual(alert["hit_count"], 1)
        self.assertTrue(alert["log_signature"])

    def test_different_query_payload_produces_different_signature(self):
        log_a = '10.0.0.1 - - [20/Oct/2026:07:00:00 +0700] "GET /login?user=admin HTTP/1.1" 200 50'
        log_b = '10.0.0.1 - - [20/Oct/2026:07:00:00 +0700] "GET /login?user=hacker HTTP/1.1" 200 50'

        sig_a = build_log_signature({"full_log": log_a, "rule": {"id": "1"}})
        sig_b = build_log_signature({"full_log": log_b, "rule": {"id": "1"}})
        self.assertNotEqual(sig_a, sig_b)

    def test_idless_alerts_not_collapsed_and_exact_reimport_idempotent(self):
        from tests.test_ui_api import SyntheticDB
        from app.database import ingest_alert_with_dedup

        db = SyntheticDB()
        self.addCleanup(db.connection.close)
        db.connection.execute(
            "CREATE UNIQUE INDEX IF NOT EXISTS wazuh.idx_test_dedup_uq ON alerts(alert_id, timestamp, agent_name, rule_id)"
        )
        class _CompatConn:
            def __init__(self, inner):
                self._inner = inner

            def execute(self, sql, params=()):
                translated = sql.replace(
                    "wazuh_ids @> %s::jsonb",
                    "EXISTS (SELECT 1 FROM json_each(wazuh_ids) WHERE value = json_extract(%s, '$[0]'))",
                )
                return self._inner.execute(translated, params)

        with db.session() as raw_conn:
            conn = _CompatConn(raw_conn)
            a1 = normalize_alert({
                "timestamp": "2026-10-21T01:02:03Z",
                "agent": {"name": "srv-1", "labels": {"tenant": "TenantA"}},
                "rule": {"id": "1001", "level": 8, "description": "Alert One"},
                "full_log": "Oct 21 01:02:03 srv-1 app: first event distinct-alpha",
            })
            a2 = normalize_alert({
                "timestamp": "2026-10-21T01:03:03Z",
                "agent": {"name": "srv-1", "labels": {"tenant": "TenantA"}},
                "rule": {"id": "1002", "level": 8, "description": "Alert Two"},
                "full_log": "Oct 21 01:03:03 srv-1 app: second event distinct-beta",
            })
            ins1, dup1 = ingest_alert_with_dedup(conn, a1)
            ins2, dup2 = ingest_alert_with_dedup(conn, a2)
            self.assertEqual((ins1, dup1), (True, False))
            self.assertEqual((ins2, dup2), (True, False))

            a3 = normalize_alert({
                "id": "wazuh-999",
                "timestamp": "2026-10-21T01:04:03Z",
                "agent": {"name": "srv-1", "labels": {"tenant": "TenantA"}},
                "rule": {"id": "1003", "level": 9, "description": "Alert Three"},
                "full_log": "Oct 21 01:04:03 srv-1 app: reimport check",
            })
            self.assertEqual(ingest_alert_with_dedup(conn, a3), (True, False))
            # Re-importing exact same alert_id is idempotent (no hit_count inflation)
            self.assertEqual(ingest_alert_with_dedup(conn, a3), (False, True))
            row = conn.execute("SELECT hit_count FROM wazuh.alerts WHERE alert_id = 'wazuh-999'").fetchone()
            self.assertEqual(row["hit_count"], 1)

    def test_exclusion_user_agent_sql_and_pg_regex_guard(self):
        from app.exclusions import EXCLUSION_FIELDS, normalize_exclusion_rule

        self.assertIn("NULLIF", EXCLUSION_FIELDS["user_agent"][0])
        with self.assertRaises(ValueError):
            normalize_exclusion_rule({"field": "url", "match": "regex", "pattern": "(?P<name>abc)"})


if __name__ == "__main__":
    unittest.main()
