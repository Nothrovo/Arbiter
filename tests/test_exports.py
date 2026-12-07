import unittest
from app.exports import (
    generate_tsv_table,
    generate_markdown_report,
    generate_gdocs_html_report,
    generate_docx_landscape_report,
    generate_xlsx_workbook,
)


class ExportTests(unittest.TestCase):
    def setUp(self):
        self.sample_alerts = [
            {
                "id": "1",
                "alert_id": "wazuh-101",
                "timestamp": "2026-10-21T10:00:00Z",
                "tenant": "TenantA",
                "agent_name": "web-srv",
                "agent_ip": "10.0.0.1",
                "rule_id": "31103",
                "rule_level": 10,
                "description": "SQL Injection attempt",
                "source_ip": "195.201.245.94",
                "abuse_score": 100,
                "vt_malicious": 8,
                "country_code": "DE",
                "hit_count": 5,
                "is_reviewed": True,
                "full_log": 'GET /index.php?id=1 UNION SELECT 1,2',
            }
        ]
        self.meta = {
            "title": "Incident Case: SQLi Attack",
            "category": "Web Attack",
            "severity": "High",
            "status": "Contained",
            "analysis": "Automated scan attempted SQL union query.",
            "conclusion": "True Positive blocked by perimeter.",
            "recommendation": "Block source IP permanently.",
        }

    def test_generate_tsv_table(self):
        tsv = generate_tsv_table(self.sample_alerts)
        self.assertIn("SQL Injection attempt", tsv)
        self.assertIn("195.201.245.94", tsv)
        self.assertIn("Rule Description", tsv)
        self.assertIn("User-Agent", tsv)
        self.assertIn("GET /index.php?id=1 UNION SELECT 1,2", tsv)
        self.assertTrue(tsv.startswith("No\tHit\tKejadian\tClient IP\tTimestamp Log\tWazuh ID"))

    def test_generate_markdown_report(self):
        md = generate_markdown_report(self.sample_alerts, self.meta)
        self.assertIn("# Incident Case: SQLi Attack", md)
        self.assertIn("SQL Injection attempt", md)
        self.assertIn("Total Kemunculan (Hits):** 5", md)
        self.assertIn("True Positive blocked by perimeter.", md)

    def test_generate_gdocs_html_report(self):
        html = generate_gdocs_html_report(self.sample_alerts, self.meta)
        self.assertIn("Incident Case: SQLi Attack", html)
        self.assertIn("badge-high", html)
        self.assertIn("195.201.245.94", html)
        self.assertIn("5x", html)
        self.assertIn("Tabel Kronologi Investigasi", html)
        self.assertIn('border="1"', html)
        self.assertIn('border: 1px solid #cbd5e0', html)
        self.assertIn("GET /index.php?id=1 UNION SELECT 1,2", html)
        self.assertIn("Full Log", html)
        self.assertIn("User-Agent", html)
        self.assertIn("Kronologi &amp; Analisis Investigasi", html)

    def test_generate_docx_landscape_report(self):
        buf = generate_docx_landscape_report(self.sample_alerts, self.meta)
        content = buf.getvalue()
        self.assertGreater(len(content), 1000)
        self.assertTrue(content.startswith(b"PK"))  # Valid docx zip magic

    def test_generate_xlsx_workbook(self):
        buf = generate_xlsx_workbook(self.sample_alerts)
        content = buf.getvalue()
        self.assertGreater(len(content), 1000)
        self.assertTrue(content.startswith(b"PK"))  # Valid xlsx zip magic

    def test_exports_sort_alerts_by_rule_id(self):
        mixed_alerts = [
            {"id": 1, "rule_id": "5710", "timestamp": "2026-10-27T10:00:00Z", "description": "sshd failure"},
            {"id": 2, "rule_id": "31101", "timestamp": "2026-10-27T09:00:00Z", "description": "web 400"},
            {"id": 3, "rule_id": "1002", "timestamp": "2026-10-27T11:00:00Z", "description": "unknown rule"},
            {"id": 4, "rule_id": "31101", "timestamp": "2026-10-27T08:00:00Z", "description": "earlier web 400"},
        ]
        tsv = generate_tsv_table(mixed_alerts)
        lines = [line.split("\t") for line in tsv.strip().split("\n")][1:]
        rule_ids = [line[12] for line in lines]
        self.assertEqual(rule_ids, ["1002", "31101", "31101", "5710"])

    def test_p2_formula_injection_and_xml_control_char_sanitization(self):
        from openpyxl import load_workbook
        from docx import Document
        from app.exports import safe_spreadsheet_cell

        self.assertEqual(safe_spreadsheet_cell("=CMD|'/C calc'!A0"), "'=CMD|'/C calc'!A0")
        self.assertEqual(safe_spreadsheet_cell("+1+1"), "'+1+1")
        self.assertEqual(safe_spreadsheet_cell("-2+3"), "'-2+3")
        self.assertEqual(safe_spreadsheet_cell("@SUM(1,2)"), "'@SUM(1,2)")
        self.assertEqual(safe_spreadsheet_cell("-"), "-")
        self.assertEqual(safe_spreadsheet_cell(42), 42)

        tricky_alerts = [
            {
                "id": 9,
                "timestamp": "2026-10-27T10:00:00Z",
                "rule_id": "5710",
                "rule_level": 10,
                "hit_count": 2,
                "tenant": "demo",
                "agent_name": "web\x01-01",
                "source_ip": "203.0.113.5",
                "description": "=HYPERLINK(\"http://evil.example\",\"click\")",
                "full_log": "bad\x00\x0b\x1fpayload\x7f",
                "parsed_details": {"method": "-", "path": "+cmd", "ua": "@evil\x02"},
                "data": {},
                "raw": {},
            }
        ]
        tsv = generate_tsv_table(tricky_alerts)
        self.assertIn("'=HYPERLINK", tsv)
        self.assertIn("'+cmd", tsv)
        self.assertIn("'@evil", tsv)

        xlsx_buf = generate_xlsx_workbook(tricky_alerts)
        wb = load_workbook(xlsx_buf)
        ws = wb.active
        row_values = [cell.value for cell in ws[2]]
        self.assertIn("'=HYPERLINK(\"http://evil.example\",\"click\")", row_values)
        self.assertTrue(any("badpayload" in str(v) for v in row_values))

        docx_buf = generate_docx_landscape_report(tricky_alerts, {"title": "Bad\x00Title\x08", "analysis": "Clean\x1fReport"})
        doc = Document(docx_buf)
        all_text = "\n".join(p.text for p in doc.paragraphs)
        self.assertIn("BadTitle", all_text)
        self.assertIn("CleanReport", all_text)


if __name__ == "__main__":
    unittest.main()
