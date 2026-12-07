"""Privacy and data-sanitization engine for Arbiter.

Ensures that internal IP addresses, passwords, tokens, URI credentials,
emails, and IPv6 addresses are redacted before logs can be shared.
"""

from __future__ import annotations

import ipaddress
import re
from typing import Any

_BEARER_HEADER_RE = re.compile(
    r"(?i)\b(authorization)\s*[:=]\s*(?:bearer|basic|token)\s+[A-Za-z0-9._~+/=-]+"
)
_SCHEME_TOKEN_RE = re.compile(
    r"(?i)\b(bearer|basic)\s+[A-Za-z0-9._~+/=-]{8,}"
)
_JSON_QUOTED_SECRET_RE = re.compile(
    r'(?i)(["\'])(password|passwd|pwd|token|api_key|apikey|secret|authorization|access_token|refresh_token|client_secret)\1\s*[:=]\s*(["\'])([^"\']*)\3'
)
_QUOTED_KEY_VAL_RE = re.compile(
    r'(?i)\b(password|passwd|pwd|token|api_key|apikey|secret|authorization|bearer|auth|access_token|refresh_token|client_secret)\s*[:=]\s*(["\'])([^"\']*)\2'
)
_UNQUOTED_KV_SECRET_RE = re.compile(
    r"(?i)\b(password|passwd|pwd|token|api_key|apikey|secret|authorization|bearer|auth|access_token|refresh_token|client_secret)\s*[:=]\s*[^\s,;\"'<>]+"
)
_URI_CRED_RE = re.compile(r"(://[^/\s:@]+):[^/\s@]+@")
_EMAIL_RE = re.compile(
    r"(?<![A-Za-z0-9._%+-])[A-Za-z0-9_%+-]+(?:\.[A-Za-z0-9_%+-]+)*@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,}\b"
)
_IPV4_RE = re.compile(r"\b(?:[0-9]{1,3}\.){3}[0-9]{1,3}\b")
_IPV6_CANDIDATE_RE = re.compile(r"(?<![A-Za-z0-9:])(?:[0-9a-fA-F]{0,4}:){2,7}[0-9a-fA-F:.]{0,15}(?![A-Za-z0-9:])")


def sanitize_text(text: Any) -> str:
    """Sanitizes raw log or output text before copying for external AI inquiry.

    Deterministic regex redactor:
    - Redacts private RFC1918 / ULA / link-local IPs -> <INTERNAL_IP>
    - Redacts loopback IPs (127.x.x.x, ::1) -> <LOCALHOST>
    - Redacts public IPs -> <EXTERNAL_IP>
    - Redacts passwords/credentials/tokens/URI secrets -> <REDACTED_SECRET>
    - Redacts emails -> <REDACTED_EMAIL>
    """
    if text is None:
        return ""
    s = str(text)

    # 1. HTTP Authorization schemes, URI passwords, JSON/quoted & unquoted secrets
    s = _BEARER_HEADER_RE.sub(r"\1=<REDACTED_SECRET>", s)
    s = _SCHEME_TOKEN_RE.sub(r"\1 <REDACTED_SECRET>", s)
    s = _URI_CRED_RE.sub(r"\1:<REDACTED_SECRET>@", s)
    s = _JSON_QUOTED_SECRET_RE.sub(lambda m: f"{m.group(1)}{m.group(2)}{m.group(1)}: {m.group(3)}<REDACTED_SECRET>{m.group(3)}", s)
    s = _QUOTED_KEY_VAL_RE.sub(lambda m: f"{m.group(1)}={m.group(2)}<REDACTED_SECRET>{m.group(2)}", s)
    s = _UNQUOTED_KV_SECRET_RE.sub(r"\1=<REDACTED_SECRET>", s)

    # 2. Email addresses (possessive quantifiers avoid backtracking ReDoS)
    s = _EMAIL_RE.sub("<REDACTED_EMAIL>", s)

    # 3. IPv4 Addresses
    def replace_ip(match: re.Match[str]) -> str:
        ip = match.group(0)
        try:
            parts = [int(p) for p in ip.split(".")]
            if any(p > 255 for p in parts):
                return ip
            if parts[0] == 127:
                return "<LOCALHOST>"
            if parts[0] == 10 or (parts[0] == 172 and 16 <= parts[1] <= 31) or (parts[0] == 192 and parts[1] == 168):
                return "<INTERNAL_IP>"
            return "<EXTERNAL_IP>"
        except Exception:
            return ip

    s = _IPV4_RE.sub(replace_ip, s)

    # 4. IPv6 Addresses (validated via ipaddress so timestamps like 12:34:56 stay intact)
    def replace_ipv6(match: re.Match[str]) -> str:
        candidate = match.group(0)
        if re.fullmatch(r"\d{1,4}:\d{2}:\d{2}(?::\d{2})*", candidate):
            return candidate
        try:
            addr = ipaddress.IPv6Address(candidate)
        except ValueError:
            return candidate
        if addr.is_loopback:
            return "<LOCALHOST>"
        if addr.is_private or addr.is_link_local or addr.is_site_local:
            return "<INTERNAL_IP>"
        return "<EXTERNAL_IP>"

    s = _IPV6_CANDIDATE_RE.sub(replace_ipv6, s)
    return s
