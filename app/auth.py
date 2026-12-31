"""Local authentication, session tokens, and role-based user management for Arbiter.

User records are stored in ``wazuh.app_settings`` (key ``auth_users``) with
PBKDF2-HMAC-SHA256 password digests encrypted at rest via ``app.secure_store``.
Session tokens are encrypted with the local Fernet secret key.
"""

from __future__ import annotations

import hashlib
import hmac
import json
import os
import re
import secrets
import sys
import threading
import time
from datetime import datetime, timezone
from typing import Any

from app.secure_store import SecretStoreError, decrypt_text, encrypt_text, is_encrypted
from app.settings import load_document, save_document

AUTH_USERS_KEY = "auth_users"
SESSION_COOKIE_NAME = "arbiter_session"
SESSION_TTL_SECONDS = 12 * 3600  # 12 hours
VALID_ROLES = {"admin", "director", "analyst"}
DEFAULT_THEME = "garnet"
VALID_THEMES = ("garnet", "dark", "light", "midnight", "ember", "forest", "violet", "contrast")
_USERNAME_RE = re.compile(r"^[A-Za-z0-9_.-]{3,50}$")
_auth_users_lock = threading.RLock()
_bootstrap_admin_password: str | None = None


def normalize_theme(value: Any) -> str:
    clean = str(value or "").strip().lower()
    return clean if clean in VALID_THEMES else DEFAULT_THEME


def _default_admin_credentials() -> tuple[str, str]:
    global _bootstrap_admin_password
    user = (os.getenv("ARBITER_ADMIN_USER") or "admin").strip() or "admin"
    password = os.getenv("ARBITER_ADMIN_PASSWORD")
    if password:
        return user, password
    with _auth_users_lock:
        if _bootstrap_admin_password is None:
            _bootstrap_admin_password = secrets.token_urlsafe(18)
            print(
                f"[Arbiter] Generated one-time bootstrap admin password for '{user}': "
                f"{_bootstrap_admin_password} — set ARBITER_ADMIN_PASSWORD or change it immediately.",
                file=sys.stderr,
                flush=True,
            )
        return user, _bootstrap_admin_password


def _hash_password(password: str, salt: str | None = None) -> str:
    salt_hex = salt or secrets.token_hex(16)
    dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt_hex.encode("ascii"), 120_000)
    raw = f"pbkdf2_sha256${salt_hex}${dk.hex()}"
    return encrypt_text(raw)


def _verify_password(password: str, stored_secret: str) -> bool:
    if not stored_secret or not isinstance(stored_secret, str):
        return False
    raw = stored_secret
    if is_encrypted(stored_secret):
        try:
            raw = decrypt_text(stored_secret)
        except SecretStoreError:
            return False
    parts = raw.split("$")
    if len(parts) != 3 or parts[0] != "pbkdf2_sha256":
        return False
    _, salt_hex, expected_hex = parts
    dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt_hex.encode("ascii"), 120_000)
    return hmac.compare_digest(dk.hex(), expected_hex)


def sanitize_user(record: dict[str, Any]) -> dict[str, Any]:
    username = str(record.get("username") or "").strip()
    role = str(record.get("role") or "analyst").strip().lower()
    if role not in VALID_ROLES:
        role = "analyst"
    return {
        "username": username,
        "display_name": str(record.get("display_name") or username).strip() or username,
        "role": role,
        "theme": normalize_theme(record.get("theme")),
        "created_at": str(record.get("created_at") or ""),
        "updated_at": str(record.get("updated_at") or ""),
    }


def _load_raw_users(conn) -> list[dict[str, Any]]:
    doc = load_document(conn, AUTH_USERS_KEY, None)
    users = doc.get("users") if isinstance(doc, dict) else None
    if isinstance(users, list) and users:
        valid = [u for u in users if isinstance(u, dict) and str(u.get("username") or "").strip()]
        if valid:
            return valid

    # Seed initial default admin account
    admin_user, admin_pass = _default_admin_credentials()
    now = datetime.now(timezone.utc).isoformat()
    seeded = [{
        "username": admin_user,
        "display_name": "Administrator",
        "role": "admin",
        "theme": DEFAULT_THEME,
        "token_version": 1,
        "password_hash": _hash_password(admin_pass),
        "created_at": now,
        "updated_at": now,
    }]
    try:
        save_document(conn, AUTH_USERS_KEY, {"users": seeded})
    except Exception:
        pass
    return seeded


def _lock_auth_row(conn) -> None:
    """Acquire a PostgreSQL row lock on auth_users during write transactions."""
    if not callable(getattr(conn, "transaction", None)):
        return
    try:
        with conn.transaction():
            conn.execute(
                "SELECT value FROM wazuh.app_settings WHERE key = %s FOR UPDATE",
                (AUTH_USERS_KEY,),
            )
    except Exception:
        pass


def _save_raw_users(conn, users: list[dict[str, Any]]) -> None:
    save_document(conn, AUTH_USERS_KEY, {"users": users})


def list_users(conn) -> list[dict[str, Any]]:
    users = _load_raw_users(conn)
    return [sanitize_user(u) for u in users]


def get_user_with_version(conn, username: str) -> tuple[dict[str, Any], int] | None:
    target = str(username or "").strip().lower()
    if not target:
        return None
    for user in _load_raw_users(conn):
        if str(user.get("username") or "").strip().lower() == target:
            try:
                ver = max(1, int(user.get("token_version") or 1))
            except (TypeError, ValueError):
                ver = 1
            return sanitize_user(user), ver
    return None


def get_user(conn, username: str) -> dict[str, Any] | None:
    found = get_user_with_version(conn, username)
    return found[0] if found else None


_DUMMY_PASSWORD_HASH = "pbkdf2_sha256$" + ("00" * 16) + "$" + ("00" * 32)


def authenticate_user(conn, username: str, password: str) -> dict[str, Any] | None:
    target = str(username or "").strip().lower()
    if not target or not password:
        return None
    users = _load_raw_users(conn)
    for user in users:
        if str(user.get("username") or "").strip().lower() == target:
            if _verify_password(password, str(user.get("password_hash") or "")):
                return sanitize_user(user)
            return None
    # Equalize PBKDF2 timing for nonexistent usernames (prevents username enumeration).
    _verify_password(password, _DUMMY_PASSWORD_HASH)
    return None


def create_user(
    conn,
    *,
    username: str,
    password: str,
    role: str = "analyst",
    display_name: str = "",
    theme: str | None = None,
) -> dict[str, Any]:
    clean_username = str(username or "").strip()
    if not _USERNAME_RE.match(clean_username):
        raise ValueError("Username harus 3–50 karakter (huruf, angka, titik, garis bawah, atau strip).")
    if not isinstance(password, str) or len(password) < 6:
        raise ValueError("Password minimal 6 karakter.")
    if len(password) > 200:
        raise ValueError("Password terlalu panjang.")
    clean_role = str(role or "analyst").strip().lower()
    if clean_role not in VALID_ROLES:
        raise ValueError("Role harus 'admin', 'director', atau 'analyst'.")
    clean_display = str(display_name or "").strip()[:100] or clean_username

    with _auth_users_lock:
        _lock_auth_row(conn)
        users = _load_raw_users(conn)
        if any(str(u.get("username") or "").strip().lower() == clean_username.lower() for u in users):
            raise ValueError(f"Username '{clean_username}' sudah terdaftar.")

        now = datetime.now(timezone.utc).isoformat()
        record = {
            "username": clean_username,
            "display_name": clean_display,
            "role": clean_role,
            "theme": normalize_theme(theme),
            "token_version": 1,
            "password_hash": _hash_password(password),
            "created_at": now,
            "updated_at": now,
        }
        users.append(record)
        _save_raw_users(conn, users)
        return sanitize_user(record)


def update_user(
    conn,
    username: str,
    *,
    password: str | None = None,
    role: str | None = None,
    display_name: str | None = None,
    theme: str | None = None,
) -> dict[str, Any]:
    target = str(username or "").strip().lower()
    if not target:
        raise ValueError("Username tidak valid.")
    with _auth_users_lock:
        _lock_auth_row(conn)
        users = _load_raw_users(conn)
        idx = next((i for i, u in enumerate(users) if str(u.get("username") or "").strip().lower() == target), None)
        if idx is None:
            raise ValueError("Pengguna tidak ditemukan.")

        record = dict(users[idx])
        revoke_sessions = False
        if role is not None and str(role).strip() != "":
            clean_role = str(role).strip().lower()
            if clean_role not in VALID_ROLES:
                raise ValueError("Role harus 'admin', 'director', atau 'analyst'.")
            if record.get("role") == "admin" and clean_role != "admin":
                admin_count = sum(1 for u in users if str(u.get("role") or "") == "admin")
                if admin_count <= 1:
                    raise ValueError("Tidak dapat mengubah role admin terakhir.")
            if clean_role != record.get("role"):
                revoke_sessions = True
            record["role"] = clean_role

        if display_name is not None:
            clean_display = str(display_name).strip()[:100]
            record["display_name"] = clean_display or record["username"]

        if theme is not None and str(theme).strip() != "":
            clean_theme = str(theme).strip().lower()
            if clean_theme not in VALID_THEMES:
                raise ValueError(f"Tema tidak valid. Pilihan: {', '.join(VALID_THEMES)}.")
            record["theme"] = clean_theme

        if password is not None and str(password) != "":
            if len(password) < 6:
                raise ValueError("Password baru minimal 6 karakter.")
            if len(password) > 200:
                raise ValueError("Password terlalu panjang.")
            record["password_hash"] = _hash_password(password)
            revoke_sessions = True

        if revoke_sessions:
            try:
                cur_ver = max(1, int(record.get("token_version") or 1))
            except (TypeError, ValueError):
                cur_ver = 1
            record["token_version"] = cur_ver + 1

        record["updated_at"] = datetime.now(timezone.utc).isoformat()
        users[idx] = record
        _save_raw_users(conn, users)
        return sanitize_user(record)


def set_user_theme(conn, username: str, theme: str) -> dict[str, Any]:
    """Persist a validated theme preference directly on a user account."""
    clean_theme = str(theme or "").strip().lower()
    if clean_theme not in VALID_THEMES:
        raise ValueError(f"Tema tidak valid. Pilihan: {', '.join(VALID_THEMES)}.")
    target = str(username or "").strip().lower()
    if not target:
        raise ValueError("Username tidak valid.")
    with _auth_users_lock:
        _lock_auth_row(conn)
        users = _load_raw_users(conn)
        idx = next((i for i, u in enumerate(users) if str(u.get("username") or "").strip().lower() == target), None)
        if idx is None:
            raise ValueError("Pengguna tidak ditemukan.")
        record = dict(users[idx])
        record["theme"] = clean_theme
        record["updated_at"] = datetime.now(timezone.utc).isoformat()
        users[idx] = record
        _save_raw_users(conn, users)
        return sanitize_user(record)


def revoke_user_sessions(conn, username: str) -> None:
    """Bump a user's token_version so all prior session tokens are invalidated."""
    target = str(username or "").strip().lower()
    if not target:
        return
    with _auth_users_lock:
        _lock_auth_row(conn)
        users = _load_raw_users(conn)
        idx = next((i for i, u in enumerate(users) if str(u.get("username") or "").strip().lower() == target), None)
        if idx is None:
            return
        record = dict(users[idx])
        try:
            cur_ver = max(1, int(record.get("token_version") or 1))
        except (TypeError, ValueError):
            cur_ver = 1
        record["token_version"] = cur_ver + 1
        record["updated_at"] = datetime.now(timezone.utc).isoformat()
        users[idx] = record
        _save_raw_users(conn, users)


def delete_user(conn, username: str, *, actor_username: str = "") -> bool:
    target = str(username or "").strip().lower()
    if not target:
        raise ValueError("Username tidak valid.")
    if actor_username and target == actor_username.strip().lower():
        raise ValueError("Anda tidak dapat menghapus akun yang sedang digunakan login.")
    with _auth_users_lock:
        _lock_auth_row(conn)
        users = _load_raw_users(conn)
        idx = next((i for i, u in enumerate(users) if str(u.get("username") or "").strip().lower() == target), None)
        if idx is None:
            raise ValueError("Pengguna tidak ditemukan.")
        if str(users[idx].get("role") or "") == "admin":
            admin_count = sum(1 for u in users if str(u.get("role") or "") == "admin")
            if admin_count <= 1:
                raise ValueError("Tidak dapat menghapus akun admin terakhir.")
        users.pop(idx)
        _save_raw_users(conn, users)
        return True


def create_session_token(
    user: dict[str, Any],
    ttl_seconds: int = SESSION_TTL_SECONDS,
    token_version: int | None = None,
) -> str:
    now = int(time.time())
    try:
        ver = max(1, int(token_version if token_version is not None else (user.get("token_version") or 1)))
    except (TypeError, ValueError):
        ver = 1
    payload = {
        "typ": "session",
        "v": ver,
        "u": str(user["username"]),
        "r": str(user.get("role") or "analyst"),
        "d": str(user.get("display_name") or user["username"]),
        "iat": now,
        "exp": now + int(ttl_seconds),
    }
    return encrypt_text(json.dumps(payload, separators=(",", ":")))


def verify_session_token(token: str | None) -> dict[str, Any] | None:
    if not token or not isinstance(token, str):
        return None
    clean = token.strip()
    if not is_encrypted(clean):
        return None
    try:
        raw = decrypt_text(clean)
        data = json.loads(raw)
    except (SecretStoreError, ValueError, TypeError):
        return None
    if not isinstance(data, dict) or data.get("typ") != "session":
        return None
    exp = data.get("exp")
    if not isinstance(exp, (int, float)) or int(time.time()) > int(exp):
        return None
    username = str(data.get("u") or "").strip()
    role = str(data.get("r") or "analyst").strip().lower()
    if not username or role not in VALID_ROLES:
        return None
    try:
        ver = max(1, int(data.get("v") or 1))
    except (TypeError, ValueError):
        return None
    return {
        "username": username,
        "role": role,
        "display_name": str(data.get("d") or username).strip() or username,
        "v": ver,
    }

