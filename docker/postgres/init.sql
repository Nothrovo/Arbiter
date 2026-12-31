-- =============================================================================
-- Arbiter — PostgreSQL Schema Initialization Script
-- Supports Wazuh alert telemetry, incident investigation, and threat intelligence
-- =============================================================================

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
CREATE INDEX IF NOT EXISTS idx_wazuh_alerts_claim_status ON wazuh.alerts(status, claimed_by, claimed_at);
CREATE INDEX IF NOT EXISTS idx_wazuh_alerts_flag_rule_status ON wazuh.alerts(flag_color, rule_status, tenant) WHERE flag_color IS NOT NULL;
CREATE INDEX IF NOT EXISTS idx_wazuh_alerts_imported_at ON wazuh.alerts(imported_at DESC);
CREATE INDEX IF NOT EXISTS idx_alert_group_members_group_id ON wazuh.alert_group_members(group_id);
CREATE INDEX IF NOT EXISTS idx_report_audit_logs_created_at ON wazuh.report_audit_logs(created_at DESC);
-- Note: highly-cardinal user_agent, url_path, referer, and arbitrary text pattern
-- dimensions intentionally do not carry broad btree indexes to prevent bloat on high-volume ingest.
