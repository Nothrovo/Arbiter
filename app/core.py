"""Core normalization, deduplication, and deterministic correlation logic for Arbiter."""

from __future__ import annotations

import json
from collections import defaultdict
from typing import Any

from app.parser import (
    as_dict,
    build_log_signature,
    clean_val,
    parse_log_line,
    parse_timestamp_iso,
    valid_ip,
)
from app.wazuh_intel import classify_alert, correlate_alerts


def _safe_int(value: Any, default: int = 0) -> int:
    if value is None or isinstance(value, bool):
        return default
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


def normalize_alert(raw: dict[str, Any]) -> dict[str, Any]:
    """Normalizes raw alert data from Wazuh/Elasticsearch into Arbiter's unified model."""
    if not isinstance(raw, dict):
        raise ValueError("Alert payload must be a JSON object.")
    raw_dict = dict(raw)
    agent = as_dict(raw_dict.get("agent"))
    agent_labels = as_dict(agent.get("labels"))
    rule = as_dict(raw_dict.get("rule"))
    data = as_dict(raw_dict.get("data"))
    vulnerability = as_dict(data.get("vulnerability"))

    # Extract Tenant
    tenant = (
        clean_val(agent_labels.get("tenant"))
        or clean_val(raw_dict.get("tenant"))
        or clean_val(raw_dict.get("tenant_id"))
        or "Default"
    )

    # Extract Source IP
    source_ip = (
        valid_ip(data.get("srcip"))
        or valid_ip(data.get("src_ip"))
        or valid_ip(data.get("source_ip"))
        or valid_ip(raw_dict.get("srcip"))
    )

    full_log = raw_dict.get("full_log") or ""
    if not isinstance(full_log, str):
        try:
            full_log = json.dumps(full_log, ensure_ascii=False)
        except Exception:
            full_log = str(full_log)

    raw_ts = raw_dict.get("timestamp") or raw_dict.get("@timestamp")
    parsed = parse_log_line(full_log, raw_ts)
    if not source_ip and parsed.get("srcip"):
        source_ip = valid_ip(parsed["srcip"])

    # Fallback to Wazuh data object for web/HTTP telemetry when raw log is terse
    url_candidate = clean_val(data.get("url") or data.get("uri") or raw_dict.get("url"))
    if url_candidate:
        if not parsed.get("uri"):
            parsed["uri"] = url_candidate
        if not parsed.get("path") or parsed.get("path") in ("syslog", "text", "-"):
            qidx = url_candidate.find("?")
            fidx = url_candidate.find("#")
            end_idx = min([i for i in (qidx, fidx) if i != -1], default=-1)
            clean_p = url_candidate[:end_idx] if end_idx != -1 else url_candidate
            if "://" in clean_p:
                slash_idx = clean_p.find("/", clean_p.find("://") + 3)
                clean_p = clean_p[slash_idx:] if slash_idx != -1 else "/"
            parsed["path"] = clean_p or "/"
    if not parsed.get("status") and (data.get("status") or data.get("id")):
        status_val = clean_val(data.get("status") or data.get("id"))
        if status_val.isdigit() and len(status_val) == 3:
            parsed["status"] = status_val
    if not parsed.get("ua") and (data.get("user_agent") or data.get("ua")):
        parsed["ua"] = clean_val(data.get("user_agent") or data.get("ua"))
    if not parsed.get("referer") and data.get("referer"):
        parsed["referer"] = clean_val(data.get("referer"))

    alert_id = clean_val(raw_dict.get("id") or raw_dict.get("_id") or raw_dict.get("wazuh_id") or "")
    wazuh_id = clean_val(raw_dict.get("wazuh_id") or raw_dict.get("_id") or alert_id)

    # Compute stable log signature for deduplication
    sig = build_log_signature(
        {
            "full_log": full_log,
            "rule": rule,
            "agent": agent,
            "tenant": tenant,
            "data": data,
        },
        parsed,
    )

    timestamp_iso = parse_timestamp_iso(raw_ts) or parsed.get("timestamp_iso") or ""

    normalized = {
        "alert_id": alert_id,
        "wazuh_id": wazuh_id,
        "timestamp": timestamp_iso,
        "tenant": tenant,
        "agent_name": clean_val(agent.get("name") or agent.get("hostname") or "-"),
        "agent_ip": clean_val(agent.get("ip") or "-"),
        "rule_id": clean_val(rule.get("id") or "-"),
        "rule_level": _safe_int(rule.get("level"), 0),
        "description": clean_val(rule.get("description") or vulnerability.get("title") or "Wazuh Alert"),
        "rule_groups": rule.get("groups") or [],
        "decoder": clean_val(as_dict(raw_dict.get("decoder")).get("name") or parsed.get("format") or "-"),
        "location": clean_val(raw_dict.get("location") or "-"),
        "source_ip": source_ip or "",
        "mitre_ids": as_dict(rule.get("mitre")).get("id") or [],
        "cve": clean_val(vulnerability.get("cve")),
        "log_signature": sig,
        "full_log": full_log,
        "previous_output": clean_val(raw_dict.get("previous_output")),
        "parsed_details": parsed,
        "data": data,
        "raw": raw_dict,
        "first_seen": timestamp_iso,
        "last_seen": timestamp_iso,
        "hit_count": 1,
        "is_reviewed": False,
        "reviewer_notes": "",
    }
    # Persist the deterministic read/classify result alongside the normalized
    # record. It is metadata only; raw logs still live in ``raw``/``full_log``.
    parsed["wazuh_intel"] = classify_alert(normalized)
    return normalized


def suggest_groups(alerts: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Local deterministic grouping; no text or log is transmitted to any model."""
    # Group by attack pattern (target host + rule), NOT by source IP: an
    # attacker rotating source IPs must collapse into ONE group, with source
    # IPs collected as a facet (source_ips), not as a grouping key. "Same
    # source + rule" is demoted to a last-resort fallback for alerts that
    # match nothing else.
    rules = [
        ("Same agent + rule", lambda a: (a.get("agent_name"), a.get("rule_id")) if a.get("agent_name") and a.get("rule_id") and a.get("rule_id") != "-" else None),
        ("Same CVE identifier", lambda a: a.get("cve") if a.get("cve") else None),
        ("Identical Log Signature", lambda a: a.get("log_signature") if a.get("log_signature") else None),
        ("Same source + rule", lambda a: (a.get("source_ip"), a.get("rule_id")) if a.get("source_ip") and a.get("rule_id") and a.get("rule_id") != "-" else None),
    ]
    out = []
    for category, keyfn in rules:
        buckets: dict[Any, list[dict[str, Any]]] = defaultdict(list)
        for alert in alerts:
            key = keyfn(alert)
            if key:
                buckets[key].append(alert)
        for key, alert_list in buckets.items():
            ids = [str(a.get("id") or a.get("alert_id")) for a in alert_list]
            unique_ids = list(dict.fromkeys(ids))
            if len(unique_ids) > 1:
                first_alert = alert_list[0]
                rule_id = str(first_alert.get("rule_id") or "-")
                rule_level = max([int(a.get("rule_level") or 0) for a in alert_list], default=0)
                descriptions = [a.get("description") for a in alert_list if a.get("description")]
                description = descriptions[0] if descriptions else "Wazuh Alert"
                agents = list(dict.fromkeys(str(a.get("agent_name")) for a in alert_list if a.get("agent_name") and a.get("agent_name") != "-"))
                source_ips = list(dict.fromkeys(str(a.get("source_ip")) for a in alert_list if a.get("source_ip") and a.get("source_ip") != "-"))
                timestamps = [str(a.get("timestamp")) for a in alert_list if a.get("timestamp")]
                time_start = min(timestamps) if timestamps else ""
                time_end = max(timestamps) if timestamps else ""
                total_hits = sum(int(a.get("hit_count") or 1) for a in alert_list)

                if category == "Same source + rule":
                    src_ip = key[0] if isinstance(key, tuple) else ""
                    title = f"Source {src_ip} · Rule {rule_id} ({description})"
                    basis = f"Korelasi IP Sumber: {src_ip} & Rule {rule_id}"
                    reason = f"Terdeteksi {len(unique_ids)} alert ({total_hits} hits) dari IP sumber {src_ip} yang memicu Rule {rule_id} ({description}) dengan Level {rule_level}."
                elif category == "Same agent + rule":
                    agent_h = key[0] if isinstance(key, tuple) else ""
                    ip_note = f" dari {len(source_ips)} IP sumber berbeda" if len(source_ips) > 1 else ""
                    title = f"Host {agent_h} · Rule {rule_id} ({description})"
                    basis = f"Korelasi Host Target: {agent_h} & Rule {rule_id}"
                    reason = f"Terdeteksi {len(unique_ids)} alert ({total_hits} hits){ip_note} pada host target '{agent_h}' yang memicu Rule {rule_id} ({description}) dengan Level {rule_level}."
                elif category == "Same CVE identifier":
                    cve_val = key if isinstance(key, str) else str(key)
                    title = f"CVE {cve_val} ({description})"
                    basis = f"Korelasi CVE Bersama: {cve_val}"
                    reason = f"Terdeteksi {len(unique_ids)} alert ({total_hits} hits) yang terkait dengan kerentanan CVE {cve_val}."
                else:
                    title = f"Signature Cluster · Rule {rule_id} ({description})"
                    basis = f"Pola Log Signature Identik · Rule {rule_id}"
                    reason = f"Terdeteksi {len(unique_ids)} alert berulang dengan pola log signature identik pada Rule {rule_id}."

                out.append({
                    "title": title,
                    "category": category,
                    "basis": basis,
                    "reason": reason,
                    "rule_id": rule_id,
                    "rule_level": rule_level,
                    "description": description,
                    "agent_name": agents[0] if agents else "",
                    "source_ips": source_ips,
                    "alert_count": len(unique_ids),
                    "total_hits": total_hits,
                    "time_start": time_start,
                    "time_end": time_end,
                    "key": list(key) if isinstance(key, tuple) else key,
                    "alert_ids": unique_ids,
                })
    return out
