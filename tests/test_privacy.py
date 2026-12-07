import unittest
from app.privacy import sanitize_text


class PrivacyTests(unittest.TestCase):
    def test_redacts_private_ip(self):
        self.assertEqual(sanitize_text("Connection from 10.20.100.252"), "Connection from <INTERNAL_IP>")
        self.assertEqual(sanitize_text("Src 192.168.1.50 dst 172.16.5.2"), "Src <INTERNAL_IP> dst <INTERNAL_IP>")

    def test_redacts_public_ip(self):
        self.assertEqual(sanitize_text("Attacker at 195.201.245.94"), "Attacker at <EXTERNAL_IP>")

    def test_redacts_localhost(self):
        self.assertEqual(sanitize_text("Service at 127.0.0.1"), "Service at <LOCALHOST>")

    def test_redacts_passwords_and_tokens(self):
        s = "POST /api/login password=MySecret123 token=abc_987654321 auth:Bearer_XYZ"
        res = sanitize_text(s)
        self.assertNotIn("MySecret123", res)
        self.assertNotIn("abc_987654321", res)
        self.assertIn("password=<REDACTED_SECRET>", res)
        self.assertIn("token=<REDACTED_SECRET>", res)

    def test_redacts_emails(self):
        s = "Alert sent to admin.soc@company.corp by analyst@domain.com"
        res = sanitize_text(s)
        self.assertNotIn("admin.soc@company.corp", res)
        self.assertNotIn("analyst@domain.com", res)
        self.assertIn("<REDACTED_EMAIL>", res)

    def test_redacts_bearer_json_uri_credentials_and_ipv6_without_redos(self):
        import time

        sample = (
            'Authorization: Bearer eyJhbGciOiJIUzI1NiJ9.payload.sig '
            'Authorization: Basic dXNlcjpwYXNz '
            '{"password": "JsonSecret!", "api_key": "sk-live-999"} '
            'password="QuotedSecret" '
            'db=postgresql://arbiter:DbPass123@10.0.0.5:5432/arbiter '
            'src=::1 gw=fe80::1 ext=2001:4860:4860::8888 at 12:34:56'
        )
        res = sanitize_text(sample)
        for secret in ("eyJhbGciOiJIUzI1NiJ9.payload.sig", "dXNlcjpwYXNz", "JsonSecret!", "sk-live-999", "QuotedSecret", "DbPass123"):
            self.assertNotIn(secret, res)
        self.assertIn("Authorization=<REDACTED_SECRET>", res)
        self.assertIn("<LOCALHOST>", res)
        self.assertIn("<INTERNAL_IP>", res)
        self.assertIn("<EXTERNAL_IP>", res)
        self.assertIn("12:34:56", res)

        t0 = time.monotonic()
        sanitize_text("a." * 15000)
        self.assertLess(time.monotonic() - t0, 0.25)


if __name__ == "__main__":
    unittest.main()
