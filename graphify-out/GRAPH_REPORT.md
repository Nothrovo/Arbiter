# Graph Report - Arbiter  (2026-12-07)

## Corpus Check
- 147 files · ~129,951 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 15 file(s) not represented in the graph (top: .css 5, (none) 4, .woff2 4)

## Summary
- 1850 nodes · 5024 edges · 98 communities (70 shown, 28 thin omitted)
- Extraction: 98% EXTRACTED · 2% INFERRED · 0% AMBIGUOUS · INFERRED: 116 edges (avg confidence: 0.88)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `6b35a6d4`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- database-workspace.test.mjs
- ref_node_assert
- test_ui_api.py
- stats/view.js
- wazuh_count
- mountWorkspace
- ApiIntegrationTests
- mount
- parser.py
- start.sh
- tenantValues
- test_wazuh_intel.py
- feature-loader.test.mjs
- ARSITEKTUR.md
- UIAPIContractTests
- AGENTS.md — Arbiter Project Context for AI Agents
- main.py
- auth.py
- lookup_remote_ip_cache_detail
- SafetyTests
- withParams
- query.py
- Arbiter
- exports.py
- triage/view.js
- wazuh_intel.py
- db
- mount
- pull/view.js
- SettingsAPITests
- test_pull_jobs.py
- app.js
- wazuh_search
- exclusions.py
- intel.py
- sidebar.test.mjs
- pull_jobs.py
- Request
- FlagWorkspaceTests
- esc
- normalize_tenants
- Arsitektur Arbiter — Web & Tools
- DatabaseTrustTests
- probe_sidecar
- render
- 8\. Instalasi
- settings.json
- _remote_profile_read_only
- query.py
- StatsEndpointContractTests
- 6.4 Skema database
- error-codes/view.js
- database.py
- SyntheticDB
- client.js
- Control
- 5\. Cara Kerja
- sanitize_text
- triage-request.test.mjs
- _normalize_wazuh_timestamp
- ⚡ Key Capabilities
- 7\. Keamanan
- get_db
- mount
- package.json
- ExclusionAPITests
- build
- Deploy config reference
- error-codes/view.js
- Code Style — Arbiter
- Deploy Arbiter
- .test_wazuh_search_exposes_resume_cursor_for_capped_range_pulls
- normalize_alert
- _NoRedirectHandler
- wazuh-queries/model.js
- 2\. Deskripsi Produk
- fix-issue.md
- validate-bash.sh
- setup-ai-symlinks.sh
- Arbiter
- SchemaMigrationOrderTests
- re
- enrich_ip
- Any
- settings.py
- test_intel_cache.py
- 🚀 Setup & Getting Started
- stats-trust.test.mjs
- Dokumentasi Arbiter
- router-history.test.mjs

## God Nodes (most connected - your core abstractions)
1. `esc()` - 96 edges
2. `json()` - 86 edges
3. `get_db()` - 79 edges
4. `icon()` - 66 edges
5. `mount()` - 59 edges
6. `errorState()` - 44 edges
7. `UIAPIContractTests` - 39 edges
8. `apiURL()` - 38 edges
9. `mount()` - 35 edges
10. `loadingRows()` - 35 edges

## Surprising Connections (you probably didn't know these)
- `5.7 Alur ekspor` --references--> `export_scope()`  [INFERRED]
  docs/ARSITEKTUR.md → app/main.py
- `Credential redaction` --references--> `wazuh_password()`  [INFERRED]
  .ai/rules/api-conventions.md → app/settings.py
- `Frontend (JS)` --references--> `esc()`  [INFERRED]
  .ai/rules/code-style.md → app/static/js/ui/primitives.js
- `7.2 Kontrol keamanan per lapisan` --references--> `esc()`  [INFERRED]
  docs/ARSITEKTUR.md → app/static/js/ui/primitives.js
- `Konsekuensi yang disadari` --references--> `esc()`  [INFERRED]
  docs/ARSITEKTUR.md → app/static/js/ui/primitives.js

## Import Cycles
- None detected.

## Communities (98 total, 28 thin omitted)

### Community 0 - "database-workspace.test.mjs"
Cohesion: 0.30
Nodes (11): syncThemeSwitcher(), applyTheme(), DEFAULT_THEME, getTheme(), initTheme(), normalizeTheme(), saveAccountTheme(), themeInfo() (+3 more)

### Community 1 - "ref_node_assert"
Cohesion: 0.09
Nodes (17): url, harness(), profiles, modelURL, mainPy, root, settingsView, triageView (+9 more)

### Community 3 - "stats/view.js"
Cohesion: 0.13
Nodes (35): BENIGN_WHITELIST_PATTERNS, CHART_OPTIONS, distributionPercentages(), drilldownScrollBehavior(), generateMarkdownSummary(), generateStatsCSV(), INJECTION_PATTERNS, isMaliciousAlert() (+27 more)

### Community 5 - "mountWorkspace"
Cohesion: 0.08
Nodes (48): caseHref(), cleanIds(), draftFrom(), draftsEqual(), evidenceParams(), filterIncidents(), incidentPayload(), incidentRoute() (+40 more)

### Community 7 - "mount"
Cohesion: 0.18
Nodes (24): clone(), DEFAULT_SETTINGS, EXCLUSION_FIELD_OPTIONS, EXCLUSION_MATCH_OPTIONS, exclusionFieldLabel(), exclusionMatchLabel(), exclusionRuleStats(), normalizeSettings() (+16 more)

### Community 8 - "parser.py"
Cohesion: 0.15
Nodes (12): extract_alerts(), first_ip_in(), kv_details(), normalize_log_for_signature(), parse_export(), parse_log_line(), parse_timestamp_iso(), parse_to_datetime() (+4 more)

### Community 10 - "tenantValues"
Cohesion: 0.13
Nodes (35): ApiError, apiURL(), copyHTML(), copyText(), download(), json(), request(), FLAG_EXPORT_FORMATS (+27 more)

### Community 11 - "test_wazuh_intel.py"
Cohesion: 0.13
Nodes (5): _active_response(), ActiveResponseReadTests, ClassificationTests, CorrelationTests, NormalizeIntegrationTests

### Community 13 - "ARSITEKTUR.md"
Cohesion: 0.33
Nodes (4): Arbiter, **DOCUMENT CONTROL**, *Dokumentasi Teknis*, **VERSION HISTORY**

### Community 15 - "AGENTS.md — Arbiter Project Context for AI Agents"
Cohesion: 0.13
Nodes (14): AGENTS.md — Arbiter Project Context for AI Agents, Architecture (frontend), Design direction: Quiet Evidence Desk, Destinations (not a monolithic page), Graph, Key policies, Privacy — STRICT, Repository layout (+6 more)

### Community 16 - "main.py"
Cohesion: 0.06
Nodes (31): init_database(), _load_profile_overrides(), is_valid_ip(), sync_remote_cache(), upsert_ip_cache(), api_alert_pull_cancel(), api_alert_pull_status(), api_auth_login() (+23 more)

### Community 17 - "auth.py"
Cohesion: 0.12
Nodes (25): authenticate_user(), create_session_token(), create_user(), _default_admin_credentials(), delete_user(), get_user(), get_user_with_version(), _hash_password() (+17 more)

### Community 18 - "lookup_remote_ip_cache_detail"
Cohesion: 0.17
Nodes (6): lookup_remote_ip_cache_detail(), _resolve_remote_db_url(), _safe_remote_cache_error(), _FakeConnection, _psycopg_modules(), RemoteCacheLookupTests

### Community 21 - "withParams"
Cohesion: 0.24
Nodes (14): mount(), load(), updateRoute(), renderAuditLogSection(), renderMonitoringDashboard(), renderReviewActivity(), renderReviewerFilter(), ROLE_LABELS (+6 more)

### Community 22 - "query.py"
Cohesion: 0.29
Nodes (4): get_facet_alert_ids(), alert_where(), is_malicious_alert_record(), positive_ids()

### Community 23 - "Arbiter"
Cohesion: 0.33
Nodes (5): Arbiter, Audience and usage, Development verification, Implemented case policy without schema changes, Product boundaries

### Community 24 - "exports.py"
Cohesion: 0.10
Nodes (18): alert_full_log(), _as_dict(), _clean_xml_text(), _evidence_fields(), export_row(), export_rows(), _first(), _flat() (+10 more)

### Community 25 - "triage/view.js"
Cohesion: 0.10
Nodes (40): resolveAlertIdsForSecondaryKeys(), intelSummary(), exclusionValuesFor(), presets, priorityLabels, roleLabels, sourceUrlFor(), verdictLabels (+32 more)

### Community 26 - "wazuh_intel.py"
Cohesion: 0.20
Nodes (21): as_dict(), clean_val(), _alert_key(), _as_json(), build_attack_chains(), _bump(), _chain_steps(), classify_alert() (+13 more)

### Community 27 - "db"
Cohesion: 0.05
Nodes (41): build, container_name, environment, network_mode, restart, volumes, context, dockerfile (+33 more)

### Community 28 - "mount"
Cohesion: 0.22
Nodes (19): flagMeta(), renderTriageSummary(), summaryRequestParams(), mount(), applyFlag(), batch(), buildReviewerFilterOptionsHTML(), closeInspector() (+11 more)

### Community 29 - "pull/view.js"
Cohesion: 0.30
Nodes (13): formatDuration(), mount(), load(), paint(), paintProgress(), poll(), pollLater(), resumeJob() (+5 more)

### Community 31 - "test_pull_jobs.py"
Cohesion: 0.11
Nodes (7): base_config(), fake_get_db(), FakeConnection, FakeTransaction, load_pull_jobs(), PullJobTests, wait_for()

### Community 32 - "app.js"
Cohesion: 0.06
Nodes (32): adminOnlyPages, applyWorkspaceSettings(), health(), help, loadWorkspaceSettings(), main, navigationMemory, pageTitles (+24 more)

### Community 33 - "wazuh_search"
Cohesion: 0.17
Nodes (3): _decompress_gzip_bounded(), _wazuh_request(), wazuh_search()

### Community 34 - "exclusions.py"
Cohesion: 0.14
Nodes (10): active_exclusion_rules(), build_exclusion_sql(), _coerce_enabled(), _escape_like(), glob_to_like(), normalize_exclusion_rule(), normalize_exclusions(), parse_wazuh_exclusion() (+2 more)

### Community 35 - "intel.py"
Cohesion: 0.12
Nodes (17): enrich_ips_with_sidecar(), _enrich_single_public_live(), extract_alert_intel_context(), fetch_sidecar_cache(), has_usable_sidecar_cache(), _json_object(), _json_value(), lookup_remote_ip_cache() (+9 more)

### Community 36 - "sidebar.test.mjs"
Cohesion: 0.33
Nodes (8): setSidebarState(), normalizeSidebarState(), readSidebarState(), SIDEBAR_KEY, toggleSidebarState(), writeSidebarState(), shell(), root

### Community 37 - "pull_jobs.py"
Cohesion: 0.18
Nodes (13): _build_windows(), cancel_job(), get_job(), _ingest(), list_jobs(), _now(), _parse_time(), _public() (+5 more)

### Community 38 - "Request"
Cohesion: 0.18
Nodes (17): list_users(), api_auth_logout(), api_auth_me(), api_create_user(), api_delete_user(), api_list_users(), api_reviewers(), api_save_wazuh_query() (+9 more)

### Community 40 - "esc"
Cohesion: 0.13
Nodes (39): /review — Code review pass, notify(), databaseIdentity(), summarizeTelemetryRange(), mount(), loadStatus(), maintain(), render() (+31 more)

### Community 41 - "normalize_tenants"
Cohesion: 0.10
Nodes (33): Agent: security-auditor, API Conventions — Arbiter, Credential redaction, Errors, Tenant scoping, escape_like(), _alert_review_owner(), _analyst_username() (+25 more)

### Community 42 - "Arsitektur Arbiter — Web & Tools"
Cohesion: 0.05
Nodes (43): 10. Failure Modes dan Degradasi, 11. Keputusan Arsitektur dan Trade-off, 12. Batas Skalabilitas, 13. Peta Direktori Arsitektural, 14. Cara Memverifikasi Arsitektur, 15. Ringkasan Arsitektur, 1. Gaya Arsitektur, 2. Diagram Konteks (C4 Level 1) (+35 more)

### Community 45 - "probe_sidecar"
Cohesion: 0.11
Nodes (3): AbuseIPDBError, SidecarEnrichTests, fake_abuse()

### Community 46 - "render"
Cohesion: 0.20
Nodes (16): applyUserPermissions(), canLeave(), checkFlagSummary(), checkPullActivity(), closeNav(), databaseChanged(), ensureAuth(), render() (+8 more)

### Community 47 - "8\. Instalasi"
Cohesion: 0.20
Nodes (10): 8.1 Prasyarat, 8.2 Metode A — Docker standalone (paling cepat), 8.3 Metode B — Host mode (PostgreSQL yang sudah ada), 8.4 Metode C — Python lokal tanpa Docker, 8.5 Konfigurasi Wazuh Indexer (opsional, untuk Realtime), 8.6 Konfigurasi AI lokal (opsional), 8.7 Login pertama, 8.8 Verifikasi instalasi (+2 more)

### Community 48 - "settings.json"
Cohesion: 0.12
Nodes (16): deny, note, model, coding, preferred, allow, note, permissions (+8 more)

### Community 50 - "query.py"
Cohesion: 0.13
Nodes (11): build_filter_sql(), _canonical_field(), _canonical_op(), _clean_value(), _error(), _escape_like(), _glob_to_like(), normalize_filter() (+3 more)

### Community 52 - "6.4 Skema database"
Cohesion: 0.15
Nodes (13): 6.1 Stack, 6.2 Modul backend, 6.3 Modul frontend, 6.4.1 `wazuh.alerts`, 6.4.2 `wazuh.analysis_groups`, 6.4.3 `wazuh.alert_group_members`, 6.4.5 `public.ip_intel_cache`, 6.4.6 Tabel Remote milik provider (+5 more)

### Community 53 - "error-codes/view.js"
Cohesion: 0.33
Nodes (8): ERROR_CODE_CATEGORIES, ERROR_CODE_SECTIONS, ERROR_CODES, filterErrorCodeSections(), mount(), render(), renderSections(), sectionBadge()

### Community 54 - "database.py"
Cohesion: 0.07
Nodes (29): _batch_insert_values(), _batch_instance(), bump_daily_metrics(), check_profile_ready(), _clean_expired_previews_locked(), create_preview_token(), get_active_profile(), get_active_profile_id() (+21 more)

### Community 55 - "SyntheticDB"
Cohesion: 0.09
Nodes (7): Backend (safe isolated suites), Design lint, Frontend, Testing — Arbiter, TriageScopeTests, load_isolated_api(), SyntheticDB

### Community 56 - "client.js"
Cohesion: 0.27
Nodes (15): caseReportRoute(), createReportSession(), exportURL(), reportAction(), reportScope(), groupOptions(), reportFallback(), reportPage() (+7 more)

### Community 57 - "Control"
Cohesion: 0.22
Nodes (3): click(), Control, fixture()

### Community 58 - "5\. Cara Kerja"
Cohesion: 0.20
Nodes (10): 5.1 Ingesti dan parsing, 5.2 Normalisasi, 5.3 Deduplikasi, 5.4 Klasifikasi, 5.5 Korelasi, 5.6 AI Triage lokal, 5.7 Triage dan insiden, 5.8 Threat intelligence dan redaksi (+2 more)

### Community 61 - "triage-request.test.mjs"
Cohesion: 0.12
Nodes (3): createSelection(), Element, requestsFor()

### Community 62 - "_normalize_wazuh_timestamp"
Cohesion: 0.29
Nodes (3): api_start_alert_pull(), _normalize_wazuh_timestamp(), _valid_timestamp()

### Community 63 - "⚡ Key Capabilities"
Cohesion: 0.18
Nodes (11): 10. Privacy-First Redactor, 11. Official Deliverables (5 Export Paths), 1. Resilient Multi-Format Ingestion, 2. High-Precision Log Dissector (No False Fields), 3. Signature-Based Deduplication & Causal Correlation, 4. Enterprise Multi-Tenant Architecture, 5. Modular Destination UI, 6. Review & Triage Workflow (+3 more)

### Community 64 - "7\. Keamanan"
Cohesion: 0.29
Nodes (7): 7.1 Prinsip desain, 7.2 Autentikasi dan otorisasi, 7.3 Rahasia saat istirahat, 7.4 Isolasi jaringan dan SSRF, 7.5 Perlindungan data dan ekspor, 7.6 Batasan keamanan yang perlu diketahui, 7\. Keamanan

### Community 65 - "get_db"
Cohesion: 0.10
Nodes (24): Agent: code-reviewer, get_db(), add_group_members(), api_database_status(), api_delete_exclusion(), api_delete_wazuh_query(), api_get_monitoring(), delete_group() (+16 more)

### Community 66 - "mount"
Cohesion: 0.54
Nodes (8): mount(), load(), pull(), render(), saveRealtime(), schedule(), realtimeSeverityLabel(), realtimeSeveritySelection()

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
Cohesion: 0.12
Nodes (9): createImportSession(), importPage(), importResult(), mount(), update(), moduleURL, click(), Control (+1 more)

### Community 72 - "Code Style — Arbiter"
Cohesion: 0.40
Nodes (4): Code Style — Arbiter, CSS, Frontend (JS), Python

### Community 73 - "Deploy Arbiter"
Cohesion: 0.40
Nodes (4): Deploy Arbiter, Local dev, Pre-deploy checks, Production (Docker Compose)

### Community 75 - "normalize_alert"
Cohesion: 0.18
Nodes (5): normalize_alert(), _safe_int(), suggest_groups(), build_log_signature(), DedupSafeguardTests

### Community 77 - "wazuh-queries/model.js"
Cohesion: 0.33
Nodes (6): buildWazuhQueries(), parseSeverityBounds(), PRESET_CATEGORIES, PRESET_WAZUH_QUERIES, QUERY_SEVERITY_OPTIONS, QUERY_TIME_OPTIONS

### Community 78 - "2\. Deskripsi Produk"
Cohesion: 0.40
Nodes (5): 2.1 Untuk siapa, 2.2 Batas produk, 2.3 Destinasi aplikasi, 2.4 Kemampuan inti, 2\. Deskripsi Produk

### Community 85 - "Arbiter"
Cohesion: 0.20
Nodes (10): Arbiter, 🛠️ Architecture & Tech Stack, Dataset calibration and limits, 📄 License, 🎯 Overview, 🔒 Security & Privacy Notice, 📖 SOC Analyst Quickstart Workflow, 🧪 Testing & Quality Assurance (+2 more)

### Community 89 - "re"
Cohesion: 0.20
Nodes (4): is_cdn_edge(), normalize_ip_address(), parse_sidecar_candidates(), _http_error_reason()

### Community 94 - "enrich_ip"
Cohesion: 0.24
Nodes (3): enrich_ip(), is_private_ip(), EnrichFallbackTests

### Community 95 - "Any"
Cohesion: 0.15
Nodes (26): with_exclusions(), api_create_report_audit_log(), _exclusion_document(), export_csv(), export_docx(), export_gdocs_html(), export_markdown(), export_preview() (+18 more)

### Community 99 - "settings.py"
Cohesion: 0.07
Nodes (32): api_add_exclusion(), api_get_settings(), api_import_exclusions(), api_list_wazuh_queries(), api_put_settings(), api_realtime_count(), api_realtime_pull(), api_test_wazuh() (+24 more)

### Community 100 - "test_intel_cache.py"
Cohesion: 0.09
Nodes (4): _FakeCursor, _FakeResult, RemoteSyncTests, _SyncConnection

### Community 101 - "🚀 Setup & Getting Started"
Cohesion: 0.29
Nodes (7): Connecting to a Neuropetra `ip_intel` database, Initial Login Credentials, Method A: Standalone Docker Setup (Fastest for new users), Method B: Host Mode (Connect to existing PostgreSQL / IP Intel), Method C: Local Python Setup (Without Docker), Prerequisites, 🚀 Setup & Getting Started

### Community 105 - "stats-trust.test.mjs"
Cohesion: 0.28
Nodes (4): flush(), harness(), startSample(), stats()

### Community 112 - "Dokumentasi Arbiter"
Cohesion: 0.15
Nodes (13): 10\. Pengembangan dan Pemeliharaan, 11\. Lisensi, 1\. Ringkasan, 3.1 Workflow analis (harian), 3.2 Workflow data, 3.3 Siklus hidup insiden, 3\. Workflow, 4.1 Alur end-to-end (+5 more)

### Community 124 - "router-history.test.mjs"
Cohesion: 0.23
Nodes (4): createRouter(), change(), parseRoute(), root

## Knowledge Gaps
- **28 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `esc()` connect `esc` to `database-workspace.test.mjs`, `stats/view.js`, `mountWorkspace`, `mount`, `tenantValues`, `withParams`, `triage/view.js`, `mount`, `pull/view.js`, `app.js`, `Arsitektur Arbiter — Web & Tools`, `render`, `6.4 Skema database`, `error-codes/view.js`, `client.js`, `get_db`, `mount`, `error-codes/view.js`, `Code Style — Arbiter`?**
  _High betweenness centrality (0.390) - this node is a cross-community bridge._
- **Are the 6 inferred relationships involving `esc()` (e.g. with `Agent: code-reviewer` and `/review — Code review pass`) actually correct?**
  _`esc()` has 6 INFERRED edges - model-reasoned connections that need verification._
- **Should `ref_node_assert` be split into smaller, more focused modules?**
  _Cohesion score 0.08819345661450925 - nodes in this community are weakly interconnected._
- **Why does `Agent: code-reviewer` connect `get_db` to `esc`, `normalize_tenants`?**
  _High betweenness centrality (0.330) - this node is a cross-community bridge._
- **Are the 2 inferred relationships involving `json()` (e.g. with `mount()` and `loadSelected()`) actually correct?**
  _`json()` has 2 INFERRED edges - model-reasoned connections that need verification._
- **Should `test_ui_api.py` be split into smaller, more focused modules?**
  _Cohesion score 0.12183908045977011 - nodes in this community are weakly interconnected._
- **Why does `tenant_clause()` connect `get_db` to `main.py`, `normalize_tenants`, `query.py`, `re`?**
  _High betweenness centrality (0.203) - this node is a cross-community bridge._