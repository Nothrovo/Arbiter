"""PostgreSQL database layer and schema migration for Arbiter."""

from __future__ import annotations

import json
from contextlib import contextmanager
from typing import Any, Generator

import psycopg
from fastapi import HTTPException
from psycopg.rows import dict_row

try:
    from psycopg_pool import ConnectionPool
except ImportError:
    ConnectionPool = None  # type: ignore[assignment,misc]

from app.config import DATABASE_URL, REMOTE_DATABASE_URL, ACTIVE_DB_PROFILE

_pools: dict[tuple[str, str, str], Any] = {}

SCHEMA_SQL = """
CREATE SCHEMA IF NOT EXISTS wazuh;

CREATE TABLE IF NOT EXISTS wazuh.alerts (
    id BIGSERIAL PRIMARY KEY,
    alert_id TEXT NOT NULL DEFAULT '',
    timestamp TEXT,
    tenant TEXT NOT NULL DEFAULT 'Default',
    agent_name TEXT,
    agent_ip TEXT,
    rule_id TEXT,
    rule_level INTEGER,
    description TEXT NOT NULL DEFAULT '',
    rule_groups JSONB NOT NULL DEFAULT '[]',
    decoder TEXT,
    location TEXT,
    source_ip TEXT,
    mitre_ids JSONB NOT NULL DEFAULT '[]',
    cve TEXT,
    data JSONB NOT NULL DEFAULT '{}',
    raw JSONB NOT NULL,
    log_signature TEXT DEFAULT '',
    hit_count INTEGER DEFAULT 1,
    first_seen TEXT,
    last_seen TEXT,
    wazuh_ids JSONB DEFAULT '[]',
    duplicate_instances JSONB DEFAULT '[]',
    parsed_details JSONB DEFAULT '{}',
    is_reviewed BOOLEAN NOT NULL DEFAULT false,
    reviewed_at TIMESTAMPTZ,
    reviewer_notes TEXT DEFAULT '',
    status TEXT NOT NULL DEFAULT 'unread',
    claimed_by TEXT,
    claimed_at TIMESTAMPTZ,
    verdict TEXT,
    reviewed_by TEXT,
    flag_color TEXT,
    flagged_by TEXT,
    flagged_at TIMESTAMPTZ,
    rule_status TEXT NOT NULL DEFAULT 'pending',
    custom_rule_id VARCHAR(50),
    rule_notes TEXT NOT NULL DEFAULT '',
    rule_updated_by TEXT,
    rule_updated_at TIMESTAMPTZ,
    imported_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE(alert_id, timestamp, agent_name, rule_id)
);

CREATE TABLE IF NOT EXISTS wazuh.alert_raw (
    alert_pk BIGINT PRIMARY KEY REFERENCES wazuh.alerts(id) ON DELETE CASCADE,
    raw JSONB NOT NULL DEFAULT '{}',
    duplicate_instances JSONB DEFAULT '[]',
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS wazuh.daily_metrics_cache (
    metric_date DATE NOT NULL,
    tenant TEXT NOT NULL DEFAULT 'Default',
    pulled_count INTEGER NOT NULL DEFAULT 0,
    reviewed_count INTEGER NOT NULL DEFAULT 0,
    tp_count INTEGER NOT NULL DEFAULT 0,
    fp_count INTEGER NOT NULL DEFAULT 0,
    benign_count INTEGER NOT NULL DEFAULT 0,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY(metric_date, tenant)
);

CREATE TABLE IF NOT EXISTS wazuh.report_audit_logs (
    id BIGSERIAL PRIMARY KEY,
    title TEXT NOT NULL,
    author TEXT NOT NULL DEFAULT 'analyst',
    format TEXT NOT NULL DEFAULT 'html',
    tenant TEXT NOT NULL DEFAULT 'all',
    alert_count INTEGER NOT NULL DEFAULT 0,
    status TEXT NOT NULL DEFAULT 'published',
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS wazuh.analysis_groups (
    id UUID PRIMARY KEY,
    title TEXT NOT NULL,
    category TEXT NOT NULL DEFAULT '',
    analysis TEXT NOT NULL DEFAULT '',
    conclusion TEXT NOT NULL DEFAULT '',
    recommendation TEXT NOT NULL DEFAULT '',
    status TEXT NOT NULL DEFAULT 'open',
    severity TEXT NOT NULL DEFAULT 'medium',
    source TEXT NOT NULL DEFAULT 'human',
    verdict TEXT NOT NULL DEFAULT 'needs_review',
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS wazuh.alert_group_members (
    alert_pk BIGINT REFERENCES wazuh.alerts(id) ON DELETE CASCADE,
    group_id UUID REFERENCES wazuh.analysis_groups(id) ON DELETE CASCADE,
    PRIMARY KEY(alert_pk, group_id)
);

CREATE TABLE IF NOT EXISTS wazuh.app_settings (
    key TEXT PRIMARY KEY,
    value JSONB NOT NULL DEFAULT '{}',
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- Fallback mock table for public.ip_intel_cache so open-source users without IP Intel don't crash
CREATE TABLE IF NOT EXISTS public.ip_intel_cache (
    ip TEXT PRIMARY KEY,
    abuse_score INTEGER,
    vt_malicious INTEGER,
    country_code TEXT,
    isp TEXT,
    attack_types TEXT[] DEFAULT '{}',
    total_alert_count INTEGER DEFAULT 1,
    last_seen TIMESTAMPTZ DEFAULT now()
);

-- Performance indices
CREATE INDEX IF NOT EXISTS idx_wazuh_alerts_source_ip ON wazuh.alerts(source_ip);
CREATE INDEX IF NOT EXISTS idx_wazuh_alerts_rule_id ON wazuh.alerts(rule_id);
CREATE INDEX IF NOT EXISTS idx_wazuh_alerts_timestamp ON wazuh.alerts(timestamp);
CREATE INDEX IF NOT EXISTS idx_wazuh_alerts_tenant ON wazuh.alerts(tenant);
CREATE INDEX IF NOT EXISTS idx_wazuh_alerts_sig ON wazuh.alerts(tenant, log_signature);
CREATE INDEX IF NOT EXISTS idx_wazuh_alerts_reviewed ON wazuh.alerts(is_reviewed);
-- Scoped stats and triage performance indices
CREATE INDEX IF NOT EXISTS idx_wazuh_alerts_tenant_timestamp ON wazuh.alerts(tenant, timestamp);
CREATE INDEX IF NOT EXISTS idx_wazuh_alerts_rule_level ON wazuh.alerts(rule_level);
CREATE INDEX IF NOT EXISTS idx_wazuh_alerts_agent_name ON wazuh.alerts(agent_name);
CREATE INDEX IF NOT EXISTS idx_wazuh_alerts_status ON wazuh.alerts((parsed_details->>'status'));
-- Batch dedup lookup by Wazuh id uses jsonb overlap/containment operators (?| and @>).
CREATE INDEX IF NOT EXISTS idx_wazuh_alerts_wazuh_ids ON wazuh.alerts USING gin (wazuh_ids);
CREATE INDEX IF NOT EXISTS idx_wazuh_alerts_tenant_alert_id ON wazuh.alerts(tenant, alert_id);
CREATE INDEX IF NOT EXISTS idx_wazuh_alerts_review_timestamp ON wazuh.alerts(is_reviewed, timestamp DESC);
CREATE INDEX IF NOT EXISTS idx_wazuh_alerts_tenant_review_timestamp ON wazuh.alerts(tenant, is_reviewed, timestamp DESC);
CREATE INDEX IF NOT EXISTS idx_wazuh_alerts_reviewed_at ON wazuh.alerts(reviewed_at DESC);
CREATE INDEX IF NOT EXISTS idx_alert_group_members_group_id ON wazuh.alert_group_members(group_id);
CREATE INDEX IF NOT EXISTS idx_report_audit_logs_created_at ON wazuh.report_audit_logs(created_at DESC);
-- idx_wazuh_alerts_claim_status, idx_wazuh_alerts_flag_rule_status, and
-- idx_wazuh_alerts_imported_at are created in init_database() AFTER ALTER TABLE.
-- Note: highly-cardinal user_agent, url_path, referer, and arbitrary text pattern
-- dimensions intentionally do not carry broad btree indexes to prevent bloat on high-volume ingest.
"""


import secrets
import threading
import time
from urllib.parse import urlparse, urlunparse, unquote

_preview_lock = threading.Lock()
_profile_lock = threading.RLock()
_preview_registry: dict[str, dict[str, Any]] = {}
PREVIEW_TOKEN_TTL = 60.0
MAX_PREVIEW_REGISTRY_SIZE = 500
PROFILE_DOC_KEY = "db_profiles"


@contextmanager
def _safe_savepoint(conn: Any) -> Generator[None, None, None]:
    """Wrap optional/fallback SQL in a savepoint so errors never poison the transaction."""
    if callable(getattr(conn, "transaction", None)):
        with conn.transaction():
            yield
    else:
        yield


def _clean_expired_previews_locked(now: float) -> None:
    expired = [tok for tok, item in _preview_registry.items() if now > item.get("expires_at", 0)]
    for tok in expired:
        _preview_registry.pop(tok, None)


def create_preview_token(
    kind: str,
    profile_id: str,
    criteria: dict[str, Any],
    count: int,
    extra: dict[str, Any] | None = None,
) -> str:
    with _preview_lock:
        now = time.time()
        _clean_expired_previews_locked(now)
        # Cap registry capacity (LRU / FIFO eviction of oldest tokens if full)
        if len(_preview_registry) >= MAX_PREVIEW_REGISTRY_SIZE:
            oldest_tokens = sorted(_preview_registry.keys(), key=lambda k: _preview_registry[k].get("created_at", 0))
            num_to_evict = len(_preview_registry) - MAX_PREVIEW_REGISTRY_SIZE + 1
            for tok in oldest_tokens[:num_to_evict]:
                _preview_registry.pop(tok, None)

        token = secrets.token_hex(16)
        _preview_registry[token] = {
            "kind": kind,
            "profile_id": profile_id,
            "criteria": criteria,
            "count": count,
            "extra": dict(extra or {}),
            "created_at": now,
            "expires_at": now + PREVIEW_TOKEN_TTL,
        }
        return token


def validate_and_consume_preview_token(token: str | None, kind: str, profile_id: str, criteria: dict[str, Any]) -> dict[str, Any]:
    if not token or not str(token).strip():
        raise HTTPException(
            status_code=400,
            detail="Eksekusi pembersihan memerlukan server-side preview_token yang valid. Buat pratinjau terlebih dahulu."
        )
    token_str = str(token).strip()
    with _preview_lock:
        now = time.time()
        _clean_expired_previews_locked(now)
        # Atomic single-use consumption: exactly one thread gets entry, others get None
        entry = _preview_registry.pop(token_str, None)

    if not entry:
        raise HTTPException(
            status_code=400,
            detail="Preview token tidak valid, telah kedaluwarsa (berlaku 60 detik), atau sudah digunakan (single-use). Lakukan pratinjau ulang."
        )
    if now > entry["expires_at"]:
        raise HTTPException(
            status_code=400,
            detail="Preview token telah kedaluwarsa (berlaku 60 detik). Lakukan pratinjau ulang."
        )
    if entry["profile_id"] != profile_id:
        raise HTTPException(
            status_code=409,
            detail=f"Target profil database telah berubah dari '{entry['profile_id']}' menjadi '{profile_id}'. Eksekusi dibatalkan demi keamanan."
        )
    if entry["kind"] != kind:
        raise HTTPException(
            status_code=400,
            detail=f"Preview token tidak sesuai jenis operasi ({entry['kind']} != {kind})."
        )
    if entry["criteria"] != criteria:
        raise HTTPException(
            status_code=400,
            detail="Kriteria pembersihan tidak cocok dengan pratinjau yang disetujui. Lakukan pratinjau ulang."
        )
    return entry


_active_profile = ACTIVE_DB_PROFILE
_db_profiles: dict[str, dict[str, Any]] = {
    "local": {
        "id": "local",
        "name": "Laptop (Lokal)",
        "url": DATABASE_URL,
        "mode": "read_write",
        "description": "PostgreSQL lokal di laptop. Workspace operasional SOC utama.",
    },
    "remote": {
        "id": "remote",
        "name": "PC Intel (Remote)",
        "url": REMOTE_DATABASE_URL,
        "mode": "read_only",
        "description": "PostgreSQL pada host IP Intel. Sumber cache reputasi dan telemetri sekunder.",
    },
}


def mask_connection_url(url: str) -> str:
    """Masks password in connection URI for safe UI display."""
    try:
        parsed = urlparse(url)
        if parsed.password:
            netloc = f"{parsed.username or ''}:***@{parsed.hostname or ''}"
            if parsed.port:
                netloc += f":{parsed.port}"
            return urlunparse(parsed._replace(netloc=netloc))
        return url
    except Exception:
        return "postgresql://***"


def get_active_profile_id() -> str:
    with _profile_lock:
        return _active_profile


def get_active_profile() -> dict[str, Any]:
    with _profile_lock:
        prof = _db_profiles.get(_active_profile, _db_profiles["local"])
        return {
            "id": prof["id"],
            "name": prof["name"],
            "mode": prof["mode"],
            "description": prof["description"],
            "masked_url": mask_connection_url(prof["url"]),
        }


def set_active_profile(profile_id: str) -> dict[str, Any]:
    global _active_profile
    with _profile_lock:
        if profile_id not in _db_profiles:
            raise HTTPException(status_code=400, detail=f"Database profile '{profile_id}' not found.")
        _active_profile = profile_id
        return get_active_profile()


def _profiles_payload() -> list[dict[str, Any]]:
    """Inventory of every selectable profile, safe to render without a connection."""
    with _profile_lock:
        active = _active_profile
        rows = list(_db_profiles.items())
    return [
        {
            "id": pid,
            "name": pdata["name"],
            "mode": pdata["mode"],
            "description": pdata["description"],
            "masked_url": mask_connection_url(pdata["url"]),
            "is_active": pid == active,
        }
        for pid, pdata in rows
    ]


REQUIRED_RELATIONS = ("wazuh.alerts", "wazuh.analysis_groups")


def check_profile_ready(profile_id: str) -> dict[str, Any]:
    """Probe a target profile for reachability and the tables Arbiter requires.

    Used before switching so an accepted login cannot strand the workspace on a
    database that lacks the Arbiter schema.
    """
    if profile_id not in _db_profiles:
        raise HTTPException(status_code=400, detail=f"Database profile '{profile_id}' not found.")
    target_url = _db_profiles[profile_id]["url"]
    start_t = time.perf_counter()
    try:
        with psycopg.connect(target_url, connect_timeout=4, row_factory=dict_row) as conn:
            missing = []
            for relation in REQUIRED_RELATIONS:
                row = conn.execute("SELECT to_regclass(%s) AS oid", (relation,)).fetchone()
                if not row or row["oid"] is None:
                    missing.append(relation)
            if missing:
                return {
                    "ok": False,
                    "latency_ms": round((time.perf_counter() - start_t) * 1000, 1),
                    "error": f"Skema Arbiter belum tersedia: tabel {', '.join(missing)} tidak ditemukan.",
                }
            # Run the same shapes of query the status/workspace endpoints need so
            # an accepted login cannot hide a missing column or permission.
            conn.execute(
                "SELECT count(*) AS n, min(timestamp) AS earliest, max(timestamp) AS latest FROM wazuh.alerts"
            ).fetchone()
            conn.execute(
                "SELECT tenant, count(*) AS count FROM wazuh.alerts GROUP BY tenant LIMIT 1"
            ).fetchall()
            conn.execute("SELECT count(*) AS n FROM wazuh.analysis_groups").fetchone()
            return {
                "ok": True,
                "latency_ms": round((time.perf_counter() - start_t) * 1000, 1),
                "error": "",
            }
    except Exception as exc:
        return {
            "ok": False,
            "latency_ms": round((time.perf_counter() - start_t) * 1000, 1),
            "error": str(exc),
        }


def get_database_status_unavailable(error: str = "") -> dict[str, Any]:
    """Degraded status payload that keeps the switch/recovery UI usable.

    The profile inventory and active identity do not require a database, so a
    failed active connection must not hide the controls needed to go back.
    """
    return {
        "status": "degraded",
        "health": {
            "available": False,
            "error": str(error).strip() or "Database aktif tidak dapat dihubungi.",
        },
        "active_profile": get_active_profile(),
        "profiles": _profiles_payload(),
        "stats": {
            "alerts": None,
            "groups": None,
            "ip_intel_records": None,
            "earliest_telemetry": None,
            "latest_telemetry": None,
        },
        "tenants": [],
        "table_sizes": {},
    }


def _persist_profile_overrides() -> bool:
    """Store the Remote profile URL encrypted in the local workspace database."""
    try:
        from app.settings import save_document
        from app.secure_store import encrypt_text

        conn = get_db_connection("local")
    except Exception:
        return False
    try:
        remote_url = str(_db_profiles.get("remote", {}).get("url") or "")
        save_document(conn, PROFILE_DOC_KEY, {"remote_url_enc": encrypt_text(remote_url)})
        conn.commit()
        return True
    except Exception:
        try:
            conn.rollback()
        except Exception:
            pass
        return False
    finally:
        try:
            conn.close()
        except Exception:
            pass


def _load_profile_overrides(conn) -> None:
    """Restore an encrypted Remote profile URL saved by a previous session."""
    try:
        from app.settings import load_document
        from app.secure_store import decrypt_text

        document = load_document(conn, PROFILE_DOC_KEY, None)
        if not isinstance(document, dict):
            return
        encrypted = str(document.get("remote_url_enc") or "")
        if not encrypted:
            return
        url = decrypt_text(encrypted)
        if url.startswith("postgresql://") or url.startswith("postgres://"):
            _db_profiles["remote"]["url"] = url
    except Exception:
        # Missing key or legacy data must not block startup.
        return


def update_profile_url(profile_id: str, new_url: str) -> dict[str, Any]:
    new_url = str(new_url).strip()
    if not (new_url.startswith("postgresql://") or new_url.startswith("postgres://")):
        raise HTTPException(status_code=400, detail="Connection URL must start with postgresql://")
    if unquote(urlparse(new_url).password or "") == "***":
        raise HTTPException(status_code=400, detail="Masked URI is display-only. Enter a complete replacement URI.")
    with _profile_lock:
        if profile_id not in _db_profiles:
            raise HTTPException(status_code=400, detail=f"Database profile '{profile_id}' not found.")
        _db_profiles[profile_id]["url"] = new_url
        close_pools()
        persisted = _persist_profile_overrides() if profile_id != "local" else True
        result = get_active_profile()
    result["persisted"] = persisted
    return result


def close_pools() -> None:
    """Close all managed PostgreSQL connection pools cleanly."""
    with _profile_lock:
        pools = list(_pools.values())
        _pools.clear()
    for pool in pools:
        try:
            pool.close()
        except Exception:
            pass


def _get_pool(prof: dict[str, Any]):
    if ConnectionPool is None or not getattr(psycopg, "__file__", None):
        return None
    key = (str(prof["id"]), str(prof["url"]), str(prof["mode"]))
    with _profile_lock:
        pool = _pools.get(key)
        if pool is not None:
            return pool
        options = "-c statement_timeout=30000"
        if prof["mode"] == "read_only":
            options += " -c default_transaction_read_only=on"
        pool = ConnectionPool(
            conninfo=prof["url"],
            min_size=1,
            max_size=20,
            timeout=10.0,
            kwargs={
                "row_factory": dict_row,
                "connect_timeout": 5,
                "options": options,
            },
            open=True,
        )
        _pools[key] = pool
        return pool


def test_db_connection(url: str | None = None, *, profile_id: str | None = None) -> dict[str, Any]:
    if profile_id is not None and profile_id not in _db_profiles:
        raise HTTPException(status_code=400, detail="Unknown database profile.")
    target_url = url or _db_profiles[profile_id or _active_profile]["url"]
    if url is not None:
        from app.settings import _reject_link_local_url
        try:
            _reject_link_local_url(target_url)
        except ValueError as exc:
            return {"ok": False, "latency_ms": 0.0, "error": str(exc)}
    start_t = time.perf_counter()
    try:
        with psycopg.connect(target_url, connect_timeout=4, row_factory=dict_row) as conn:
            row = conn.execute("SELECT version() AS v").fetchone()
            ver = row["v"] if row else "PostgreSQL"
            elapsed = time.perf_counter() - start_t
            return {
                "ok": True,
                "latency_ms": round(elapsed * 1000, 1),
                "version": ver.split(",")[0] if ver else "PostgreSQL",
            }
    except Exception:
        elapsed = time.perf_counter() - start_t
        return {
            "ok": False,
            "latency_ms": round(elapsed * 1000, 1),
            "error": "Koneksi ke database gagal atau timeout. Periksa host, port, dan kredensial.",
        }


def get_db_connection(profile_id: str | None = None):
    """Returns a psycopg connection with dictionary row formatting for the active profile."""
    with _profile_lock:
        target_pid = profile_id or _active_profile
        prof = dict(_db_profiles.get(target_pid, _db_profiles["local"]))
    connect_kwargs: dict[str, Any] = {"row_factory": dict_row, "connect_timeout": 5}
    if prof["mode"] == "read_only":
        connect_kwargs["options"] = "-c default_transaction_read_only=on"
    try:
        conn = psycopg.connect(prof["url"], **connect_kwargs)
        if prof["mode"] == "read_only":
            try:
                conn.read_only = True
            except (AttributeError, TypeError):
                pass
        try:
            conn._arbiter_profile_id = prof["id"]
            conn._arbiter_profile_mode = prof["mode"]
        except (AttributeError, TypeError):
            pass
        return conn
    except Exception as exc:
        raise HTTPException(
            status_code=503,
            detail=f"Database connection error ({prof['name']}). Periksa layanan PostgreSQL.",
        ) from exc


def get_database_status(conn: psycopg.Connection | Any | None = None) -> dict[str, Any]:
    """Returns comprehensive database details, health metrics, and tenant distribution."""
    active_conn = conn if conn is not None else get_db_connection()
    own_conn = conn is None
    try:
        alerts_n = active_conn.execute("SELECT count(*) AS n FROM wazuh.alerts").fetchone()["n"]
        groups_n = active_conn.execute("SELECT count(*) AS n FROM wazuh.analysis_groups").fetchone()["n"]
        intel_n = 0
        try:
            with _safe_savepoint(active_conn):
                intel_n = active_conn.execute("SELECT count(*) AS n FROM public.ip_intel_cache").fetchone()["n"]
        except Exception:
            pass

        time_range = active_conn.execute("""
            SELECT min(timestamp) AS earliest, max(timestamp) AS latest
            FROM wazuh.alerts
        """).fetchone()

        tenants = active_conn.execute("""
            SELECT tenant, count(*) AS count
            FROM wazuh.alerts
            GROUP BY tenant
            ORDER BY count DESC, tenant ASC
        """).fetchall()

        table_sizes = {}
        try:
            with _safe_savepoint(active_conn):
                alerts_size = active_conn.execute("SELECT pg_size_pretty(pg_total_relation_size('wazuh.alerts')) AS sz").fetchone()["sz"]
                groups_size = active_conn.execute("SELECT pg_size_pretty(pg_total_relation_size('wazuh.analysis_groups')) AS sz").fetchone()["sz"]
                table_sizes = {"wazuh.alerts": alerts_size, "wazuh.analysis_groups": groups_size}
        except Exception:
            table_sizes = {"wazuh.alerts": "N/A (Local SQLite/Memory)", "wazuh.analysis_groups": "N/A"}

        return {
            "status": "ok",
            "health": {"available": True, "error": ""},
            "active_profile": get_active_profile(),
            "profiles": _profiles_payload(),
            "stats": {
                "alerts": alerts_n,
                "groups": groups_n,
                "ip_intel_records": intel_n,
                "earliest_telemetry": time_range["earliest"] if time_range else None,
                "latest_telemetry": time_range["latest"] if time_range else None,
            },
            "tenants": tenants or [],
            "table_sizes": table_sizes,
        }
    finally:
        if own_conn:
            active_conn.close()


def purge_alerts(
    conn: psycopg.Connection,
    *,
    older_than_days: int | None = None,
    time_from: str | None = None,
    time_to: str | None = None,
    tenant: str = "all",
    dry_run: bool = True,
    preview_token: str | None = None,
    expected_profile: str | None = None,
) -> dict[str, Any]:
    raw_pid = getattr(conn, "_arbiter_profile_id", None)
    conn_pid = raw_pid if isinstance(raw_pid, str) else None
    with _profile_lock:
        current_active = _active_profile
        if conn_pid and conn_pid != current_active:
            raise HTTPException(
                status_code=409,
                detail=f"Profil database beralih di tengah pemrosesan ('{conn_pid}' -> '{current_active}'). Permintaan dibatalkan.",
            )
        active = _db_profiles.get(conn_pid or current_active, _db_profiles["local"])

    if expected_profile and str(expected_profile).strip() != active["id"]:
        raise HTTPException(
            status_code=409,
            detail=f"Target profil database tidak cocok (aktif: '{active['id']}', diharapkan: '{expected_profile}').",
        )
    if not dry_run and active["mode"] == "read_only":
        raise HTTPException(
            status_code=403,
            detail=f"Database '{active['name']}' dalam mode Read-Only. Beralih ke profil Laptop (Lokal) untuk pembersihan data.",
        )

    criteria = {
        "tenant": tenant or "all",
        "older_than_days": older_than_days,
        "time_from": str(time_from).strip() if time_from else "",
        "time_to": str(time_to).strip() if time_to else "",
    }

    if older_than_days is not None and (older_than_days <= 0 or older_than_days > 36500):
        raise HTTPException(status_code=400, detail="Parameter older_than_days harus berupa bilangan bulat positif.")

    def _build_where(frozen_cutoff: str | None = None) -> tuple[str, list[Any], str | None]:
        clauses: list[str] = []
        params: list[Any] = []
        cutoff_val: str | None = None
        if tenant and tenant != "all":
            clauses.append("tenant = %s")
            params.append(tenant)
        if older_than_days is not None:
            from datetime import datetime, timezone, timedelta
            cutoff_val = frozen_cutoff or (datetime.now(timezone.utc) - timedelta(days=older_than_days)).strftime("%Y-%m-%dT%H:%M:%SZ")
            clauses.append("(timestamp IS NOT NULL AND timestamp <> '' AND timestamp < %s)")
            params.append(cutoff_val)
        if time_from and str(time_from).strip():
            clauses.append("timestamp >= %s")
            params.append(str(time_from).strip())
        if time_to and str(time_to).strip():
            clauses.append("timestamp <= %s")
            params.append(str(time_to).strip())
        if not clauses:
            raise HTTPException(status_code=400, detail="Tentukan minimal satu filter pembersihan (rentang waktu, hari, atau tenant).")
        return "WHERE " + " AND ".join(clauses), params, cutoff_val

    if dry_run:
        where_sql, params, cutoff_val = _build_where()
        matching = conn.execute(f"SELECT count(*) AS n FROM wazuh.alerts {where_sql}", params).fetchone()["n"]
        extra = {"cutoff": cutoff_val} if cutoff_val else None
        token = create_preview_token("alerts", active["id"], criteria, matching, extra=extra)
        return {"dry_run": True, "count": matching, "preview_token": token, "profile": active["id"]}

    # Validate criteria existence before consuming token, then freeze preview cutoff on execution
    _build_where()
    entry = validate_and_consume_preview_token(preview_token, "alerts", active["id"], criteria)
    frozen_cutoff = (entry.get("extra") or {}).get("cutoff")
    where_sql, params, _ = _build_where(frozen_cutoff=frozen_cutoff)
    cur = conn.execute(f"DELETE FROM wazuh.alerts {where_sql}", params)
    actual_deleted = cur.rowcount if (cur and hasattr(cur, "rowcount") and cur.rowcount is not None and cur.rowcount >= 0) else entry.get("count", 0)
    return {"dry_run": False, "deleted": actual_deleted}


def purge_incidents(
    conn: psycopg.Connection,
    *,
    status_filter: str = "closed_only",
    dry_run: bool = True,
    preview_token: str | None = None,
    expected_profile: str | None = None,
) -> dict[str, Any]:
    raw_pid = getattr(conn, "_arbiter_profile_id", None)
    conn_pid = raw_pid if isinstance(raw_pid, str) else None
    with _profile_lock:
        current_active = _active_profile
        if conn_pid and conn_pid != current_active:
            raise HTTPException(
                status_code=409,
                detail=f"Profil database beralih di tengah pemrosesan ('{conn_pid}' -> '{current_active}'). Permintaan dibatalkan.",
            )
        active = _db_profiles.get(conn_pid or current_active, _db_profiles["local"])

    if expected_profile and str(expected_profile).strip() != active["id"]:
        raise HTTPException(
            status_code=409,
            detail=f"Target profil database tidak cocok (aktif: '{active['id']}', diharapkan: '{expected_profile}').",
        )
    if not dry_run and active["mode"] == "read_only":
        raise HTTPException(
            status_code=403,
            detail=f"Database '{active['name']}' dalam mode Read-Only. Beralih ke profil Laptop (Lokal) untuk pembersihan data.",
        )

    valid_statuses = {"closed_only", "all", "closed", "resolved", "open", "in_progress"}
    if status_filter not in valid_statuses:
        raise HTTPException(status_code=400, detail=f"Kriteria kasus '{status_filter}' tidak valid.")

    criteria = {"status_filter": status_filter}

    clauses: list[str] = []
    params: list[Any] = []
    if status_filter == "closed_only":
        clauses.append("status IN ('closed', 'resolved')")
    elif status_filter == "all":
        pass
    else:
        clauses.append("status = %s")
        params.append(status_filter)

    where_sql = ("WHERE " + " AND ".join(clauses)) if clauses else ""
    count_sql = f"SELECT count(*) AS n FROM wazuh.analysis_groups {where_sql}"
    matching = conn.execute(count_sql, params).fetchone()["n"]

    if dry_run:
        token = create_preview_token("incidents", active["id"], criteria, matching)
        return {"dry_run": True, "count": matching, "preview_token": token, "profile": active["id"]}

    validate_and_consume_preview_token(preview_token, "incidents", active["id"], criteria)
    cur = conn.execute(f"DELETE FROM wazuh.analysis_groups {where_sql}", params)
    actual_deleted = cur.rowcount if (cur and hasattr(cur, "rowcount") and cur.rowcount is not None and cur.rowcount >= 0) else matching
    return {"dry_run": False, "deleted": actual_deleted}


@contextmanager
def get_db() -> Generator[psycopg.Connection, None, None]:
    with _profile_lock:
        prof = dict(_db_profiles.get(_active_profile, _db_profiles["local"]))
    pool = _get_pool(prof)
    if pool is None:
        conn = get_db_connection()
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()
        return
    try:
        with pool.connection() as conn:
            if prof["mode"] == "read_only":
                try:
                    conn.read_only = True
                except (AttributeError, TypeError):
                    pass
            try:
                conn._arbiter_profile_id = prof["id"]
                conn._arbiter_profile_mode = prof["mode"]
            except (AttributeError, TypeError):
                pass
            try:
                yield conn
                conn.commit()
            except Exception:
                conn.rollback()
                raise
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(
            status_code=503,
            detail=f"Database connection error ({prof['name']}). Periksa layanan PostgreSQL.",
        ) from exc


def init_database() -> None:
    """Executes schema migrations and ensures indices exist."""
    with get_db() as conn:
        conn.execute(SCHEMA_SQL)
        # Upgrade legacy jsonb_path_ops GIN index so ?| overlap queries use the index.
        try:
            idx_row = conn.execute(
                "SELECT pg_get_indexdef(c.oid) AS def "
                "FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace "
                "WHERE n.nspname = 'wazuh' AND c.relname = 'idx_wazuh_alerts_wazuh_ids'"
            ).fetchone()
            if idx_row and "jsonb_path_ops" in str(idx_row.get("def") or ""):
                conn.execute("DROP INDEX IF EXISTS wazuh.idx_wazuh_alerts_wazuh_ids")
                conn.execute(
                    "CREATE INDEX IF NOT EXISTS idx_wazuh_alerts_wazuh_ids "
                    "ON wazuh.alerts USING gin (wazuh_ids)"
                )
        except Exception:
            pass
        # Idempotent migration for databases created before the AI triage verdict column.
        conn.execute(
            "ALTER TABLE wazuh.analysis_groups "
            "ADD COLUMN IF NOT EXISTS verdict TEXT NOT NULL DEFAULT 'needs_review'"
        )
        # Idempotent migrations for PRD v1.3 concurrency, claim locking, and verdict tracking.
        for col_sql in (
            "ALTER TABLE wazuh.alerts ADD COLUMN IF NOT EXISTS status TEXT NOT NULL DEFAULT 'unread'",
            "ALTER TABLE wazuh.alerts ADD COLUMN IF NOT EXISTS claimed_by TEXT",
            "ALTER TABLE wazuh.alerts ADD COLUMN IF NOT EXISTS claimed_at TIMESTAMPTZ",
            "ALTER TABLE wazuh.alerts ADD COLUMN IF NOT EXISTS verdict TEXT",
            "ALTER TABLE wazuh.alerts ADD COLUMN IF NOT EXISTS reviewed_by TEXT",
            "ALTER TABLE wazuh.alerts ADD COLUMN IF NOT EXISTS flag_color TEXT",
            "ALTER TABLE wazuh.alerts ADD COLUMN IF NOT EXISTS flagged_by TEXT",
            "ALTER TABLE wazuh.alerts ADD COLUMN IF NOT EXISTS flagged_at TIMESTAMPTZ",
            "ALTER TABLE wazuh.alerts ADD COLUMN IF NOT EXISTS rule_status TEXT NOT NULL DEFAULT 'pending'",
            "ALTER TABLE wazuh.alerts ADD COLUMN IF NOT EXISTS custom_rule_id VARCHAR(50)",
            "ALTER TABLE wazuh.alerts ADD COLUMN IF NOT EXISTS rule_notes TEXT NOT NULL DEFAULT ''",
            "ALTER TABLE wazuh.alerts ADD COLUMN IF NOT EXISTS rule_updated_by TEXT",
            "ALTER TABLE wazuh.alerts ADD COLUMN IF NOT EXISTS rule_updated_at TIMESTAMPTZ",
            "ALTER TABLE wazuh.alerts ADD COLUMN IF NOT EXISTS imported_at TIMESTAMPTZ NOT NULL DEFAULT now()",
        ):
            conn.execute(col_sql)
        # The index depends on columns that older databases only gain above.
        conn.execute(
            "CREATE INDEX IF NOT EXISTS idx_wazuh_alerts_claim_status "
            "ON wazuh.alerts(status, claimed_by, claimed_at)"
        )
        conn.execute(
            "CREATE INDEX IF NOT EXISTS idx_wazuh_alerts_flag_rule_status "
            "ON wazuh.alerts(flag_color, rule_status, tenant) WHERE flag_color IS NOT NULL"
        )
        conn.execute(
            "CREATE INDEX IF NOT EXISTS idx_wazuh_alerts_imported_at "
            "ON wazuh.alerts(imported_at DESC)"
        )
        _load_profile_overrides(conn)


def bump_daily_metrics(
    conn: Any,
    tenant: str,
    *,
    pulled_delta: int = 0,
    reviewed_delta: int = 0,
    verdict: str | None = None,
    metric_date: str | None = None,
) -> None:
    """Upsert daily metrics aggregation cache (PRD Section 4: avoid full table COUNT(*) scans)."""
    from datetime import datetime, timezone

    date_str = metric_date or datetime.now(timezone.utc).date().isoformat()
    unit_verdict = max(1, int(reviewed_delta or 0))
    tp_d = unit_verdict if verdict == "tp" else 0
    fp_d = unit_verdict if verdict == "fp" else 0
    benign_d = unit_verdict if verdict == "benign" else 0
    try:
        with _safe_savepoint(conn):
            conn.execute(
                """INSERT INTO wazuh.daily_metrics_cache(
                       metric_date, tenant, pulled_count, reviewed_count, tp_count, fp_count, benign_count, updated_at
                   ) VALUES(%s, %s, %s, %s, %s, %s, %s, now())
                   ON CONFLICT(metric_date, tenant) DO UPDATE SET
                       pulled_count = GREATEST(0, wazuh.daily_metrics_cache.pulled_count + EXCLUDED.pulled_count),
                       reviewed_count = GREATEST(0, wazuh.daily_metrics_cache.reviewed_count + EXCLUDED.reviewed_count),
                       tp_count = GREATEST(0, wazuh.daily_metrics_cache.tp_count + EXCLUDED.tp_count),
                       fp_count = GREATEST(0, wazuh.daily_metrics_cache.fp_count + EXCLUDED.fp_count),
                       benign_count = GREATEST(0, wazuh.daily_metrics_cache.benign_count + EXCLUDED.benign_count),
                       updated_at = now()""",
                (date_str, tenant or "Default", pulled_delta, reviewed_delta, tp_d, fp_d, benign_d),
            )
    except Exception:
        pass


def purge_raw_alerts(
    conn: psycopg.Connection,
    *,
    retention_days: int = 30,
    tenant: str = "all",
    dry_run: bool = True,
    preview_token: str | None = None,
    expected_profile: str | None = None,
) -> dict[str, Any]:
    """PRD Section 3.A Data Retention: purge raw payload extension older than 30-90 days while retaining metadata & verdicts forever."""
    raw_pid = getattr(conn, "_arbiter_profile_id", None)
    conn_pid = raw_pid if isinstance(raw_pid, str) else None
    with _profile_lock:
        current_active = _active_profile
        if conn_pid and conn_pid != current_active:
            raise HTTPException(
                status_code=409,
                detail=f"Profil database beralih di tengah pemrosesan ('{conn_pid}' -> '{current_active}'). Permintaan dibatalkan.",
            )
        active = _db_profiles.get(conn_pid or current_active, _db_profiles["local"])

    if expected_profile and str(expected_profile).strip() != active["id"]:
        raise HTTPException(
            status_code=409,
            detail=f"Target profil database tidak cocok (aktif: '{active['id']}', diharapkan: '{expected_profile}').",
        )
    if not dry_run and active["mode"] == "read_only":
        raise HTTPException(
            status_code=403,
            detail=f"Database '{active['name']}' dalam mode Read-Only. Beralih ke profil Laptop (Lokal) untuk pembersihan data.",
        )

    if not (1 <= int(retention_days) <= 3650):
        raise HTTPException(status_code=400, detail="Parameter retention_days harus antara 1 dan 3650 hari.")

    from datetime import datetime, timedelta, timezone

    criteria = {"tenant": tenant or "all", "retention_days": int(retention_days)}

    def _raw_where(cutoff_val: str) -> tuple[str, list[Any]]:
        clauses = [
            "(a.timestamp IS NOT NULL AND a.timestamp <> '' AND a.timestamp < %s)",
            "(a.raw::text NOT IN ('{}', 'null', '') OR a.duplicate_instances::text NOT IN ('[]', 'null', ''))",
        ]
        params: list[Any] = [cutoff_val]
        if tenant and tenant != "all":
            clauses.append("a.tenant = %s")
            params.append(tenant)
        return "WHERE " + " AND ".join(clauses), params

    if dry_run:
        cutoff = (datetime.now(timezone.utc) - timedelta(days=int(retention_days))).strftime("%Y-%m-%dT%H:%M:%SZ")
        where_sql, params = _raw_where(cutoff)
        matching = conn.execute(
            f"SELECT count(*) AS n FROM wazuh.alerts a {where_sql}",
            params,
        ).fetchone()["n"]
        token = create_preview_token("raw_retention", active["id"], criteria, matching, extra={"cutoff": cutoff})
        return {
            "dry_run": True,
            "count": matching,
            "retention_days": int(retention_days),
            "cutoff": cutoff,
            "preview_token": token,
            "profile": active["id"],
        }

    entry = validate_and_consume_preview_token(preview_token, "raw_retention", active["id"], criteria)
    cutoff = (entry.get("extra") or {}).get("cutoff") or (
        datetime.now(timezone.utc) - timedelta(days=int(retention_days))
    ).strftime("%Y-%m-%dT%H:%M:%SZ")
    where_sql, params = _raw_where(cutoff)
    conn.execute(
        f"DELETE FROM wazuh.alert_raw WHERE alert_pk IN (SELECT a.id FROM wazuh.alerts a {where_sql})",
        params,
    )
    cur = conn.execute(
        f"UPDATE wazuh.alerts a SET raw = '{{}}'::jsonb, duplicate_instances = '[]'::jsonb {where_sql}",
        params,
    )
    actual_cleaned = cur.rowcount if (cur and hasattr(cur, "rowcount") and cur.rowcount is not None and cur.rowcount >= 0) else entry.get("count", 0)
    return {"dry_run": False, "cleaned": actual_cleaned, "retention_days": int(retention_days)}


def ingest_alert_with_dedup(conn: psycopg.Connection, a: dict[str, Any]) -> tuple[bool, bool]:
    """Ingests an alert with safeguard against identical Wazuh IDs and signature-based hit aggregation.

    Returns:
        (inserted, deduplicated)
    """
    alert_id = str(a.get("alert_id") or a.get("id") or "").strip()
    wazuh_id = str(a.get("wazuh_id") or alert_id).strip()
    tenant = a.get("tenant") or "Default"
    sig = a.get("log_signature") or ""
    timestamp = a.get("timestamp") or ""

    # Safeguard 1: Exact alert already exists by non-empty alert_id or contained in wazuh_ids
    if alert_id or wazuh_id:
        id_clauses: list[str] = []
        id_params: list[Any] = []
        if alert_id:
            id_clauses.append("alert_id = %s")
            id_params.append(alert_id)
        if wazuh_id:
            id_clauses.append("wazuh_ids @> %s::jsonb")
            id_params.append(json.dumps([wazuh_id]))
        existing_by_id = conn.execute(
            f"""SELECT id, last_seen FROM wazuh.alerts
                WHERE ({' OR '.join(id_clauses)}) AND tenant = %s
                LIMIT 1""",
            (*id_params, tenant),
        ).fetchone()
        if existing_by_id:
            existing_pk = existing_by_id["id"] if isinstance(existing_by_id, dict) else existing_by_id[0]
            cur_last = str(existing_by_id.get("last_seen") or "") if isinstance(existing_by_id, dict) else ""
            if timestamp and (not cur_last or timestamp > cur_last):
                conn.execute(
                    "UPDATE wazuh.alerts SET last_seen = %s WHERE id = %s",
                    (timestamp, existing_pk),
                )
            return False, True

    # Safeguard 2: Signature deduplication across identical recurring logs
    instance_meta = {
        "id": alert_id or wazuh_id,
        "timestamp": timestamp,
        "agent_name": a.get("agent_name"),
        "agent_ip": a.get("agent_ip"),
        "location": a.get("location"),
        "full_log": a.get("full_log"),
    }

    if sig:
        existing_sig = conn.execute(
            """SELECT id, hit_count, first_seen, last_seen, wazuh_ids, duplicate_instances 
               FROM wazuh.alerts 
               WHERE tenant = %s AND log_signature = %s AND log_signature != '' 
               LIMIT 1""",
            (tenant, sig),
        ).fetchone()

        if existing_sig:
            pk = existing_sig["id"]
            current_count = existing_sig["hit_count"] or 1
            existing_w_ids = existing_sig["wazuh_ids"] or []
            if isinstance(existing_w_ids, str):
                try:
                    existing_w_ids = json.loads(existing_w_ids)
                except ValueError:
                    existing_w_ids = []
            existing_instances = existing_sig["duplicate_instances"] or []
            if isinstance(existing_instances, str):
                try:
                    existing_instances = json.loads(existing_instances)
                except ValueError:
                    existing_instances = []

            if wazuh_id and wazuh_id not in existing_w_ids:
                existing_w_ids.append(wazuh_id)
            existing_instances.append(instance_meta)
            if len(existing_instances) > 100:
                existing_instances = existing_instances[-100:]

            # Update time bounds
            times = [t for t in (existing_sig["first_seen"], existing_sig["last_seen"], timestamp) if t]
            first_t = min(times) if times else timestamp
            last_t = max(times) if times else timestamp

            conn.execute(
                """UPDATE wazuh.alerts 
                   SET hit_count = %s,
                       first_seen = %s,
                       last_seen = %s,
                       wazuh_ids = %s::jsonb,
                       duplicate_instances = %s::jsonb
                   WHERE id = %s""",
                (
                    current_count + 1,
                    first_t,
                    last_t,
                    json.dumps(existing_w_ids),
                    json.dumps(existing_instances, ensure_ascii=False),
                    pk,
                ),
            )
            return False, True  # Deduplicated into existing row

    # New distinct alert row
    wazuh_ids = [wazuh_id] if wazuh_id else []
    instances = [instance_meta]

    values = (
        alert_id,
        timestamp,
        tenant,
        a.get("agent_name"),
        a.get("agent_ip"),
        a.get("rule_id"),
        a.get("rule_level"),
        a.get("description"),
        json.dumps(a.get("rule_groups") or []),
        a.get("decoder"),
        a.get("location"),
        a.get("source_ip"),
        json.dumps(a.get("mitre_ids") or []),
        a.get("cve"),
        json.dumps(a.get("data") or {}),
        json.dumps(a.get("raw") or {}, ensure_ascii=False),
        sig,
        1,
        timestamp,
        timestamp,
        json.dumps(wazuh_ids),
        json.dumps(instances, ensure_ascii=False),
        json.dumps(a.get("parsed_details") or {}),
        False,
        "",
    )

    cur = conn.execute(
        """INSERT INTO wazuh.alerts(
            alert_id, timestamp, tenant, agent_name, agent_ip, rule_id, rule_level,
            description, rule_groups, decoder, location, source_ip, mitre_ids,
            cve, data, raw, log_signature, hit_count, first_seen, last_seen,
            wazuh_ids, duplicate_instances, parsed_details, is_reviewed, reviewer_notes
        ) VALUES(
            %s, %s, %s, %s, %s, %s, %s, %s, %s::jsonb, %s, %s, %s, %s::jsonb,
            %s, %s::jsonb, %s::jsonb, %s, %s, %s, %s, %s::jsonb, %s::jsonb, %s::jsonb, %s, %s
        ) ON CONFLICT(alert_id, timestamp, agent_name, rule_id) DO NOTHING RETURNING id""",
        values,
    )

    inserted_row = cur.fetchone()
    if inserted_row:
        new_pk = inserted_row["id"] if isinstance(inserted_row, dict) else inserted_row[0]
        try:
            with _safe_savepoint(conn):
                conn.execute(
                    """INSERT INTO wazuh.alert_raw(alert_pk, raw, duplicate_instances)
                       VALUES(%s, %s::jsonb, %s::jsonb)
                       ON CONFLICT(alert_pk) DO UPDATE SET raw = EXCLUDED.raw, duplicate_instances = EXCLUDED.duplicate_instances""",
                    (
                        new_pk,
                        json.dumps(a.get("raw") or {}, ensure_ascii=False),
                        json.dumps(instances, ensure_ascii=False),
                    ),
                )
        except Exception:
            pass
        bump_daily_metrics(conn, tenant, pulled_delta=1)
        return True, False
    return False, False


def _batch_instance(a: dict[str, Any], alert_id: str, wazuh_id: str, timestamp: str) -> dict[str, Any]:
    """Instance metadata kept inside `duplicate_instances` for signature dedup."""
    return {
        "id": alert_id or wazuh_id,
        "timestamp": timestamp,
        "agent_name": a.get("agent_name"),
        "agent_ip": a.get("agent_ip"),
        "location": a.get("location"),
        "full_log": a.get("full_log"),
    }


def _batch_insert_values(a: dict[str, Any], row: dict[str, Any]) -> tuple[Any, ...]:
    return (
        row["alert_id"],
        row["timestamp"],
        row["tenant"],
        a.get("agent_name"),
        a.get("agent_ip"),
        a.get("rule_id"),
        a.get("rule_level"),
        a.get("description"),
        json.dumps(a.get("rule_groups") or []),
        a.get("decoder"),
        a.get("location"),
        a.get("source_ip"),
        json.dumps(a.get("mitre_ids") or []),
        a.get("cve"),
        json.dumps(a.get("data") or {}),
        json.dumps(a.get("raw") or {}, ensure_ascii=False),
        row["log_signature"],
        row["hit_count"],
        row["first_seen"],
        row["last_seen"],
        json.dumps(row["wazuh_ids"]),
        json.dumps(row["duplicate_instances"], ensure_ascii=False),
        json.dumps(a.get("parsed_details") or {}),
        False,
        "",
    )


def ingest_alerts_batch(conn: psycopg.Connection, alerts: list[dict[str, Any]]) -> tuple[int, int, int]:
    """Ingest a page of normalized alerts with one preload query and batched writes.

    Same dedup semantics as `ingest_alert_with_dedup`, but the expensive
    per-alert SELECT/UPDATE round-trips are collapsed into:
      1. one lookup for alert ids / wazuh ids / signatures in the page,
      2. in-memory maps for repeated ids and recurring signatures,
      3. one `executemany` for row updates and inserts.

    Returns (inserted, deduplicated, failed). Callers should run this inside a
    transaction and fall back to the per-row function if the batch fails.
    """
    if not alerts:
        return 0, 0, 0

    by_alert: dict[tuple[str, str], dict[str, Any]] = {}
    by_wazuh: dict[tuple[str, str], dict[str, Any]] = {}
    by_sig: dict[tuple[str, str], dict[str, Any]] = {}
    tenants: set[str] = set()
    alert_ids: set[str] = set()
    wazuh_ids: set[str] = set()
    signatures: set[str] = set()

    prepared: list[dict[str, Any]] = []
    for a in alerts:
        alert_id = str(a.get("alert_id") or a.get("id") or "").strip()
        wazuh_id = str(a.get("wazuh_id") or alert_id).strip()
        tenant = a.get("tenant") or "Default"
        timestamp = a.get("timestamp") or ""
        signature = str(a.get("log_signature") or "")
        prepared.append({
            "alert": a,
            "alert_id": alert_id,
            "wazuh_id": wazuh_id,
            "tenant": tenant,
            "timestamp": timestamp,
            "signature": signature,
        })
        tenants.add(tenant)
        if alert_id:
            alert_ids.add(alert_id)
        if wazuh_id:
            wazuh_ids.add(wazuh_id)
        if signature:
            signatures.add(signature)

    tenant_list = sorted(tenants)
    existing_by_id: dict[int, dict[str, Any]] = {}

    def register(row: dict[str, Any]) -> None:
        existing_by_id[row["id"]] = row
        tenant = row.get("tenant") or "Default"
        if row.get("alert_id"):
            by_alert[(tenant, row["alert_id"])] = row
        for value in row.get("wazuh_ids") or []:
            if isinstance(value, str) and value:
                by_wazuh[(tenant, value)] = row
        if row.get("log_signature"):
            by_sig[(tenant, row["log_signature"])] = row

    select_columns = (
        "id, tenant, alert_id, wazuh_ids, log_signature, hit_count, "
        "first_seen, last_seen, duplicate_instances"
    )
    if alert_ids or signatures:
        rows = conn.execute(
            f"""SELECT {select_columns} FROM wazuh.alerts
                WHERE tenant = ANY(%s)
                  AND (alert_id = ANY(%s) OR (log_signature = ANY(%s) AND log_signature <> ''))""",
            (tenant_list, sorted(alert_ids) or [""], sorted(signatures) or [""]),
        ).fetchall()
        for row in rows:
            register(row)
    if wazuh_ids:
        rows = conn.execute(
            f"""SELECT {select_columns} FROM wazuh.alerts
                WHERE tenant = ANY(%s) AND wazuh_ids ?| %s::text[]""",
            (tenant_list, sorted(wazuh_ids)),
        ).fetchall()
        for row in rows:
            register(row)

    new_alerts: list[dict[str, Any]] = []
    dirty: set[int] = set()
    deduplicated = 0

    for item in prepared:
        a = item["alert"]
        alert_id = item["alert_id"]
        wazuh_id = item["wazuh_id"]
        tenant = item["tenant"]
        timestamp = item["timestamp"]
        signature = item["signature"]

        row = by_alert.get((tenant, alert_id)) if alert_id else None
        if row is None and wazuh_id:
            row = by_wazuh.get((tenant, wazuh_id))
        if row is not None:
            # Exact alert_id / wazuh_id re-pull is idempotent: do not inflate hit_count.
            existing_last = row.get("last_seen")
            if timestamp and (not existing_last or str(timestamp) > str(existing_last)):
                row["last_seen"] = timestamp
                if row.get("id") is not None:
                    dirty.add(row["id"])
            deduplicated += 1
            continue

        if signature:
            row = by_sig.get((tenant, signature))
            if row is not None:
                instance = _batch_instance(a, alert_id, wazuh_id, timestamp)
                row["hit_count"] = (row.get("hit_count") or 1) + 1
                wazuh_list = row.get("wazuh_ids") or []
                if wazuh_id and wazuh_id not in wazuh_list:
                    wazuh_list = [*wazuh_list, wazuh_id]
                row["wazuh_ids"] = wazuh_list
                instances = row.get("duplicate_instances") or []
                row["duplicate_instances"] = [*instances, instance][-100:]
                times = [t for t in (row.get("first_seen"), row.get("last_seen"), timestamp) if t]
                row["first_seen"] = min(times) if times else timestamp
                row["last_seen"] = max(times) if times else timestamp
                if row.get("id") is not None:
                    dirty.add(row["id"])
                deduplicated += 1
                continue

        instance = _batch_instance(a, alert_id, wazuh_id, timestamp)
        row = {
            "id": None,
            "tenant": tenant,
            "alert_id": alert_id,
            "timestamp": timestamp,
            "log_signature": signature,
            "hit_count": 1,
            "first_seen": timestamp,
            "last_seen": timestamp,
            "wazuh_ids": [wazuh_id] if wazuh_id else [],
            "duplicate_instances": [instance],
            "alert": a,
        }
        new_alerts.append(row)
        if alert_id:
            by_alert[(tenant, alert_id)] = row
        if wazuh_id:
            by_wazuh[(tenant, wazuh_id)] = row
        if signature:
            by_sig[(tenant, signature)] = row

    updates = []
    for row_id in dirty:
        row = existing_by_id.get(row_id)
        if not row:
            continue
        updates.append((
            row["hit_count"],
            row["first_seen"],
            row["last_seen"],
            json.dumps(row.get("wazuh_ids") or []),
            json.dumps(row.get("duplicate_instances") or [], ensure_ascii=False),
            row_id,
        ))
    if updates:
        conn.executemany(
            """UPDATE wazuh.alerts
               SET hit_count = %s, first_seen = %s, last_seen = %s,
                   wazuh_ids = %s::jsonb, duplicate_instances = %s::jsonb
               WHERE id = %s""",
            updates,
        )

    inserted = 0
    if new_alerts:
        insert_values = [_batch_insert_values(row["alert"], row) for row in new_alerts]
        insert_sql = """INSERT INTO wazuh.alerts(
                alert_id, timestamp, tenant, agent_name, agent_ip, rule_id, rule_level,
                description, rule_groups, decoder, location, source_ip, mitre_ids,
                cve, data, raw, log_signature, hit_count, first_seen, last_seen,
                wazuh_ids, duplicate_instances, parsed_details, is_reviewed, reviewer_notes
            ) VALUES(
                %s, %s, %s, %s, %s, %s, %s, %s, %s::jsonb, %s, %s, %s, %s::jsonb,
                %s, %s::jsonb, %s::jsonb, %s, %s, %s, %s, %s::jsonb, %s::jsonb, %s::jsonb, %s, %s
            ) ON CONFLICT(alert_id, timestamp, agent_name, rule_id) DO NOTHING"""
        if callable(getattr(conn, "cursor", None)):
            with conn.cursor() as cur:
                cur.executemany(insert_sql, insert_values)
                rc = getattr(cur, "rowcount", None)
                inserted = rc if isinstance(rc, int) and rc >= 0 else len(insert_values)
        else:
            conn.executemany(insert_sql, insert_values)
            inserted = len(insert_values)
        if inserted > 0:
            per_tenant_counts: dict[str, int] = {}
            for row in new_alerts:
                t_name = str(row.get("tenant") or "Default")
                per_tenant_counts[t_name] = per_tenant_counts.get(t_name, 0) + 1
            for t_name, cnt in per_tenant_counts.items():
                bump_daily_metrics(conn, t_name, pulled_delta=cnt)

    return inserted, deduplicated, 0
