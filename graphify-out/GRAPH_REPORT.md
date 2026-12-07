# Graph Report - Arbiter  (2026-12-02)

## Corpus Check
- 152 files · ~143,551 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 15 file(s) not represented in the graph (top: .css 5, (none) 4, .woff2 4)

## Summary
- 1966 nodes · 5413 edges · 90 communities (65 shown, 25 thin omitted)
- Extraction: 98% EXTRACTED · 2% INFERRED · 0% AMBIGUOUS · INFERRED: 125 edges (avg confidence: 0.88)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `558bad39`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- database-workspace.test.mjs
- ref_node_assert
- test_ui_api.py
- stats/view.js
- mountWorkspace
- ApiIntegrationTests
- loadingRows
- AITriageAPITests
- start.sh
- tenantValues
- feature-loader.test.mjs
- ARSITEKTUR.md
- UIAPIContractTests
- AGENTS.md — Arbiter Project Context for AI Agents
- main.py
- test_settings.py
- lookup_remote_ip_cache_detail
- settings.py
- SafetyTests
- normalize_alert
- api_get_ai_triage
- Arbiter
- exports.py
- mount
- re
- db
- SettingsAPITests
- test_pull_jobs.py
- app.js
- json
- exclusions.py
- sidebar.test.mjs
- pull_jobs.py
- get
- FlagWorkspaceTests
- icon
- get_db
- Arsitektur Arbiter — Web & Tools
- ai_triage.py
- DatabaseTrustTests
- probe_sidecar
- settings.json
- query.py
- StatsEndpointContractTests
- test_schema_migrations.py
- database.py
- SyntheticDB
- client.js
- Control
- wazuh_intel.py
- sanitize_text
- triage-request.test.mjs
- Testing — Arbiter
- ⚡ Key Capabilities
- package.json
- ExclusionAPITests
- build
- Deploy config reference
- error-codes/view.js
- Code Style — Arbiter
- Deploy Arbiter
- .test_wazuh_search_exposes_resume_cursor_for_capped_range_pulls
- wazuh-queries/model.js
- secure_store.py
- suggestions_with_fallback
- fix-issue.md
- validate-bash.sh
- setup-ai-symlinks.sh
- Arbiter
- diagnose_realtime_pull.py
- intel.py
- 5. Arsitektur Tools (Backend)
- enrich_ip
- normalize_tenants
- 4. Arsitektur Web (Frontend)
- load_settings
- test_intel_cache.py
- 🚀 Setup & Getting Started
- 8. Deployment
- stats-trust.test.mjs
- 6. Arsitektur Data
- 7. Arsitektur Keamanan
- Dokumentasi Arbiter
- router-history.test.mjs

## God Nodes (most connected - your core abstractions)
1. `esc()` - 105 edges
2. `json()` - 93 edges
3. `get_db()` - 84 edges
4. `icon()` - 75 edges
5. `mount()` - 59 edges
6. `mount()` - 53 edges
7. `AITriageAPITests` - 47 edges
8. `errorState()` - 44 edges
9. `UIAPIContractTests` - 39 edges
10. `apiURL()` - 38 edges

## Surprising Connections (you probably didn't know these)
- `5.6 AI Triage lokal` --references--> `safe_alerts()`  [INFERRED]
  docs/DOKUMENTASI.md → app/ai_triage.py
- `7.5 Perlindungan data dan ekspor` --references--> `safe_alerts()`  [INFERRED]
  docs/DOKUMENTASI.md → app/ai_triage.py
- `Frontend (JS)` --references--> `esc()`  [INFERRED]
  .ai/rules/code-style.md → app/static/js/ui/primitives.js
- `Konsekuensi yang disadari` --references--> `esc()`  [INFERRED]
  docs/ARSITEKTUR.md → app/static/js/ui/primitives.js
- `6.3 Modul frontend` --references--> `esc()`  [INFERRED]
  docs/DOKUMENTASI.md → app/static/js/ui/primitives.js

## Import Cycles
- None detected.

## Communities (90 total, 25 thin omitted)

### Community 0 - "database-workspace.test.mjs"
Cohesion: 0.26
Nodes (14): createNavigationMemory(), paramsForScope(), applyTheme(), clearStoredTheme(), DEFAULT_THEME, getTheme(), initTheme(), normalizeTheme() (+6 more)

### Community 1 - "ref_node_assert"
Cohesion: 0.09
Nodes (18): url, harness(), profiles, harness(), status, modelURL, mainPy, root (+10 more)

### Community 3 - "stats/view.js"
Cohesion: 0.12
Nodes (39): /review — Code review pass, notify(), BENIGN_WHITELIST_PATTERNS, CHART_OPTIONS, distributionPercentages(), drilldownScrollBehavior(), generateMarkdownSummary(), generateStatsCSV() (+31 more)

### Community 5 - "mountWorkspace"
Cohesion: 0.08
Nodes (52): caseHref(), cleanIds(), draftFrom(), draftsEqual(), evidenceParams(), filterIncidents(), incidentPayload(), incidentRoute() (+44 more)

### Community 7 - "loadingRows"
Cohesion: 0.12
Nodes (43): formatDuration(), mount(), paint(), paintProgress(), poll(), pollLater(), resumeJob(), stopPolling() (+35 more)

### Community 8 - "AITriageAPITests"
Cohesion: 0.04
Nodes (3): suggest_groups(), AITriageAPITests, fake_search()

### Community 10 - "tenantValues"
Cohesion: 0.12
Nodes (40): FLAG_EXPORT_FORMATS, FLAG_EXPORT_KEYS, FLAG_GROUP_BY_OPTIONS, FLAG_META_MAP, FLAG_TABS, flagBadge(), flagExportFormat(), flagExportParams() (+32 more)

### Community 13 - "ARSITEKTUR.md"
Cohesion: 0.33
Nodes (4): Arbiter, **DOCUMENT CONTROL**, *Dokumentasi Teknis*, **VERSION HISTORY**

### Community 15 - "AGENTS.md — Arbiter Project Context for AI Agents"
Cohesion: 0.13
Nodes (14): AGENTS.md — Arbiter Project Context for AI Agents, Architecture (frontend), Design direction: Quiet Evidence Desk, Destinations (not a monolithic page), Graph, Key policies, Privacy — STRICT, Repository layout (+6 more)

### Community 16 - "main.py"
Cohesion: 0.09
Nodes (21): is_valid_ip(), _alert_review_owner(), api_ai_test(), api_ai_triage_save(), api_auth_login(), api_auth_logout(), api_create_report_audit_log(), api_database_config() (+13 more)

### Community 17 - "test_settings.py"
Cohesion: 0.17
Nodes (10): create_session_token(), _verify_password(), verify_session_token(), decrypt_text(), encrypt_text(), _fernet(), is_encrypted(), _key_path() (+2 more)

### Community 18 - "lookup_remote_ip_cache_detail"
Cohesion: 0.15
Nodes (5): lookup_remote_ip_cache_detail(), _FakeConnection, _FakeResult, _psycopg_modules(), RemoteCacheLookupTests

### Community 19 - "settings.py"
Cohesion: 0.09
Nodes (8): _http_error_reason(), _normalize_wazuh_timestamp(), test_wazuh_connection(), _valid_timestamp(), wazuh_alert_query(), wazuh_count(), _wazuh_opener(), _wazuh_request()

### Community 21 - "normalize_alert"
Cohesion: 0.16
Nodes (5): extract_active_response(), _active_response(), ActiveResponseReadTests, CorrelationTests, NormalizeIntegrationTests

### Community 22 - "api_get_ai_triage"
Cohesion: 0.10
Nodes (25): get_triage_state_key(), safe_alerts(), _ai_triage_batch_size(), _ai_triage_candidate_count(), _ai_triage_exclude_ids(), _ai_triage_pick_state(), _ai_triage_progress(), _ai_triage_read_only() (+17 more)

### Community 23 - "Arbiter"
Cohesion: 0.33
Nodes (5): Arbiter, Audience and usage, Development verification, Implemented case policy without schema changes, Product boundaries

### Community 24 - "exports.py"
Cohesion: 0.07
Nodes (34): alert_full_log(), _as_dict(), _evidence_fields(), export_row(), export_rows(), _first(), _flat(), generate_docx_landscape_report() (+26 more)

### Community 25 - "mount"
Cohesion: 0.09
Nodes (60): aiSeverityKey(), alertFacts(), alertIndex(), boundedInteger(), DEFAULT_BATCH, formatWibWindowLabel(), GROUP_BY_OPTIONS, groupAlerts() (+52 more)

### Community 26 - "re"
Cohesion: 0.11
Nodes (15): normalize_alert(), as_dict(), build_log_signature(), extract_alerts(), first_ip_in(), kv_details(), normalize_log_for_signature(), parse_export() (+7 more)

### Community 27 - "db"
Cohesion: 0.06
Nodes (35): build, container_name, environment, network_mode, restart, volumes, context, dockerfile (+27 more)

### Community 31 - "test_pull_jobs.py"
Cohesion: 0.11
Nodes (7): base_config(), fake_get_db(), FakeConnection, FakeTransaction, load_pull_jobs(), PullJobTests, wait_for()

### Community 32 - "app.js"
Cohesion: 0.06
Nodes (45): adminOnlyPages, applyUserPermissions(), applyWorkspaceSettings(), canLeave(), checkFlagSummary(), checkPullActivity(), closeNav(), databaseChanged() (+37 more)

### Community 33 - "json"
Cohesion: 0.12
Nodes (46): apiURL(), json(), save(), mount(), load(), databaseIdentity(), summarizeTelemetryRange(), mount() (+38 more)

### Community 34 - "exclusions.py"
Cohesion: 0.12
Nodes (13): active_exclusion_rules(), build_exclusion_sql(), _coerce_enabled(), _escape_like(), glob_to_like(), normalize_exclusion_rule(), normalize_exclusions(), parse_wazuh_exclusion() (+5 more)

### Community 36 - "sidebar.test.mjs"
Cohesion: 0.33
Nodes (7): setSidebarState(), normalizeSidebarState(), readSidebarState(), SIDEBAR_KEY, toggleSidebarState(), writeSidebarState(), root

### Community 37 - "pull_jobs.py"
Cohesion: 0.17
Nodes (14): api_alert_pull_cancel(), _build_windows(), cancel_job(), get_job(), list_jobs(), _now(), _parse_time(), _public() (+6 more)

### Community 38 - "get"
Cohesion: 0.09
Nodes (19): api_alert_pull_status(), api_database_status(), api_flags_summary(), api_get_monitoring(), api_list_alert_pulls(), _expire_stale_claims(), favicon(), get_alert_detail() (+11 more)

### Community 40 - "icon"
Cohesion: 0.12
Nodes (32): copyText(), renderMonitoringDashboard(), renderReviewActivity(), renderReviewerFilter(), ROLE_LABELS, claimBadge(), intelBadge(), intelSummary() (+24 more)

### Community 41 - "get_db"
Cohesion: 0.12
Nodes (38): list_users(), bump_daily_metrics(), get_db(), _analyst_username(), api_auth_me(), api_create_user(), api_delete_user(), api_flag_alerts() (+30 more)

### Community 42 - "Arsitektur Arbiter — Web & Tools"
Cohesion: 0.15
Nodes (13): 10. Failure Modes dan Degradasi, 11. Keputusan Arsitektur dan Trade-off, 12. Batas Skalabilitas, 13. Peta Direktori Arsitektural, 14. Cara Memverifikasi Arsitektur, 15. Ringkasan Arsitektur, 1. Gaya Arsitektur, 2. Diagram Konteks (C4 Level 1) (+5 more)

### Community 43 - "ai_triage.py"
Cohesion: 0.08
Nodes (27): Backend (safe isolated suites), ai_triage(), _alert_tenant(), _as_mapping(), _cluster_alerts(), _cluster_prompt(), current_wib_window_key(), format_wib_window_label() (+19 more)

### Community 45 - "probe_sidecar"
Cohesion: 0.09
Nodes (5): AbuseIPDBError, normalize_ip_address(), probe_sidecar(), SidecarEnrichTests, fake_abuse()

### Community 48 - "settings.json"
Cohesion: 0.12
Nodes (16): deny, note, model, coding, preferred, allow, note, permissions (+8 more)

### Community 50 - "query.py"
Cohesion: 0.13
Nodes (11): build_filter_sql(), _canonical_field(), _canonical_op(), _clean_value(), _error(), _escape_like(), _glob_to_like(), normalize_filter() (+3 more)

### Community 54 - "database.py"
Cohesion: 0.07
Nodes (36): _batch_insert_values(), _batch_instance(), check_profile_ready(), _clean_expired_previews_locked(), create_preview_token(), get_active_profile(), get_active_profile_id(), get_database_status() (+28 more)

### Community 56 - "client.js"
Cohesion: 0.20
Nodes (20): ApiError, copyHTML(), download(), request(), performFlagExport(), caseReportRoute(), createReportSession(), exportURL() (+12 more)

### Community 57 - "Control"
Cohesion: 0.22
Nodes (3): click(), Control, fixture()

### Community 58 - "wazuh_intel.py"
Cohesion: 0.17
Nodes (20): clean_val(), _alert_key(), _as_json(), build_attack_chains(), _bump(), _chain_steps(), classify_alert(), correlate_alerts() (+12 more)

### Community 61 - "triage-request.test.mjs"
Cohesion: 0.12
Nodes (3): createSelection(), Element, requestsFor()

### Community 62 - "Testing — Arbiter"
Cohesion: 0.50
Nodes (3): Design lint, Frontend, Testing — Arbiter

### Community 63 - "⚡ Key Capabilities"
Cohesion: 0.17
Nodes (12): 10. Privacy-First Redactor, 11. Official Deliverables (5 Export Paths), 1. Resilient Multi-Format Ingestion, 2. High-Precision Log Dissector (No False Fields), 3. Signature-Based Deduplication & Causal Correlation, 4. Enterprise Multi-Tenant Architecture, 5. Modular Destination UI, 6. Local AI Triage & Persistent Daily Case Grouping (`#/ai-triage`) (+4 more)

### Community 67 - "package.json"
Cohesion: 0.20
Nodes (9): description, engines, node, name, private, scripts, test, type (+1 more)

### Community 69 - "build"
Cohesion: 0.29
Nodes (6): build, volumes, context, dockerfile, services, arbiter

### Community 70 - "Deploy config reference"
Cohesion: 0.33
Nodes (5): Containers, Deploy config reference, Environment variables, Reverse proxy (optional), Secrets

### Community 71 - "error-codes/view.js"
Cohesion: 0.09
Nodes (17): ERROR_CODE_CATEGORIES, ERROR_CODE_SECTIONS, ERROR_CODES, filterErrorCodeSections(), mount(), render(), renderSections(), sectionBadge() (+9 more)

### Community 72 - "Code Style — Arbiter"
Cohesion: 0.40
Nodes (4): Code Style — Arbiter, CSS, Frontend (JS), Python

### Community 73 - "Deploy Arbiter"
Cohesion: 0.40
Nodes (4): Deploy Arbiter, Local dev, Pre-deploy checks, Production (Docker Compose)

### Community 75 - "wazuh-queries/model.js"
Cohesion: 0.33
Nodes (6): buildWazuhQueries(), parseSeverityBounds(), PRESET_CATEGORIES, PRESET_WAZUH_QUERIES, QUERY_SEVERITY_OPTIONS, QUERY_TIME_OPTIONS

### Community 76 - "secure_store.py"
Cohesion: 0.34
Nodes (12): authenticate_user(), create_user(), _default_admin_credentials(), delete_user(), get_user(), _hash_password(), _load_raw_users(), normalize_theme() (+4 more)

### Community 85 - "Arbiter"
Cohesion: 0.20
Nodes (10): Arbiter, 🛠️ Architecture & Tech Stack, Dataset calibration and limits, 📄 License, 🎯 Overview, 🔒 Security & Privacy Notice, 📖 SOC Analyst Quickstart Workflow, 🧪 Testing & Quality Assurance (+2 more)

### Community 88 - "diagnose_realtime_pull.py"
Cohesion: 0.38
Nodes (3): _fmt(), main(), _existing()

### Community 89 - "intel.py"
Cohesion: 0.09
Nodes (14): enrich_ips_with_sidecar(), extract_alert_intel_context(), fetch_sidecar_cache(), has_usable_sidecar_cache(), is_cdn_edge(), _json_object(), _json_value(), lookup_remote_ip_cache() (+6 more)

### Community 92 - "5. Arsitektur Tools (Backend)"
Cohesion: 0.25
Nodes (8): 5.1 Peta modul dan dependensi, 5.2 Tanggung jawab per modul, 5.3 Lapisan request, 5.4 Alur ingest end-to-end, 5.6 Alur AI Triage, 5.7 Alur ekspor, 5.8 Profil database dan pemeliharaan, 5. Arsitektur Tools (Backend)

### Community 94 - "enrich_ip"
Cohesion: 0.28
Nodes (3): enrich_ip(), is_private_ip(), EnrichFallbackTests

### Community 95 - "normalize_tenants"
Cohesion: 0.11
Nodes (23): Agent: code-reviewer, Agent: security-auditor, with_exclusions(), add_group_members(), delete_group(), enrich_intel(), export_scope(), flag_export_scope() (+15 more)

### Community 96 - "4. Arsitektur Web (Frontend)"
Cohesion: 0.29
Nodes (7): 4.1 Lapisan frontend, 4.2 Pola feature module, 4.3 Routing dan scope, 4.4 Alur render satu halaman, 4.5 Login gate dan hak tampilan, 4.6 State yang tidak dipersistensi, 4. Arsitektur Web (Frontend)

### Community 99 - "load_settings"
Cohesion: 0.07
Nodes (29): API Conventions — Arbiter, Credential redaction, Errors, Tenant scoping, api_add_exclusion(), api_delete_exclusion(), api_delete_wazuh_query(), api_get_settings() (+21 more)

### Community 100 - "test_intel_cache.py"
Cohesion: 0.09
Nodes (7): _remote_profile_read_only(), _resolve_remote_db_url(), sync_remote_cache(), upsert_ip_cache(), _FakeCursor, RemoteSyncTests, _SyncConnection

### Community 101 - "🚀 Setup & Getting Started"
Cohesion: 0.33
Nodes (6): Connecting to a Neuropetra `ip_intel` database, Method A: Standalone Docker Setup (Fastest for new users), Method B: Host Mode (Connect to existing PostgreSQL / IP Intel), Method C: Local Python Setup (Without Docker), Prerequisites, 🚀 Setup & Getting Started

### Community 103 - "8. Deployment"
Cohesion: 0.33
Nodes (6): 8.1 Topologi A — Docker standalone, 8.2 Topologi B — Host mode, 8.3 Topologi C — Python lokal, 8.4 Topologi D — Reverse proxy TLS, 8.5 Startup sequence, 8. Deployment

### Community 105 - "stats-trust.test.mjs"
Cohesion: 0.28
Nodes (4): flush(), harness(), startSample(), stats()

### Community 109 - "6. Arsitektur Data"
Cohesion: 0.40
Nodes (5): 6.1 ERD, 6.2 Penyimpanan JSONB, 6.3 Indeks, 6.4 Kepemilikan data, 6. Arsitektur Data

### Community 110 - "7. Arsitektur Keamanan"
Cohesion: 0.50
Nodes (4): 7.1 Trust boundary, 7.2 Kontrol keamanan per lapisan, 7.3 Batas yang harus dijaga saat deployment, 7. Arsitektur Keamanan

### Community 112 - "Dokumentasi Arbiter"
Cohesion: 0.04
Nodes (49): 10\. Pengembangan dan Pemeliharaan, 11\. Lisensi, 1\. Ringkasan, 2.1 Untuk siapa, 2.2 Batas produk, 2.3 Destinasi aplikasi, 2.4 Kemampuan inti, 2\. Deskripsi Produk (+41 more)

### Community 124 - "router-history.test.mjs"
Cohesion: 0.23
Nodes (4): createRouter(), change(), parseRoute(), root

## Knowledge Gaps
- **25 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `esc()` connect `stats/view.js` to `app.js`, `json`, `mountWorkspace`, `error-codes/view.js`, `Code Style — Arbiter`, `icon`, `tenantValues`, `loadingRows`, `Arsitektur Arbiter — Web & Tools`, `7. Arsitektur Keamanan`, `Dokumentasi Arbiter`, `client.js`, `mount`, `normalize_tenants`?**
  _High betweenness centrality (0.373) - this node is a cross-community bridge._
- **Are the 6 inferred relationships involving `esc()` (e.g. with `Agent: code-reviewer` and `/review — Code review pass`) actually correct?**
  _`esc()` has 6 INFERRED edges - model-reasoned connections that need verification._
- **Should `ref_node_assert` be split into smaller, more focused modules?**
  _Cohesion score 0.08534850640113797 - nodes in this community are weakly interconnected._
- **Why does `Agent: code-reviewer` connect `normalize_tenants` to `get_db`, `stats/view.js`?**
  _High betweenness centrality (0.205) - this node is a cross-community bridge._
- **Are the 2 inferred relationships involving `json()` (e.g. with `mount()` and `loadSelected()`) actually correct?**
  _`json()` has 2 INFERRED edges - model-reasoned connections that need verification._
- **Should `test_ui_api.py` be split into smaller, more focused modules?**
  _Cohesion score 0.1166429587482219 - nodes in this community are weakly interconnected._
- **Why does `safe_alerts()` connect `api_get_ai_triage` to `main.py`, `ai_triage.py`, `Dokumentasi Arbiter`, `7. Arsitektur Keamanan`?**
  _High betweenness centrality (0.146) - this node is a cross-community bridge._