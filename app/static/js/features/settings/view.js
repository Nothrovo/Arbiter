import {json} from '../../api/client.js';
import {esc, icon, errorState, loadingRows} from '../../ui/primitives.js';
import {THEMES, getTheme, saveAccountTheme} from '../../ui/theme.js';
import {
  REALTIME_SEVERITY_OPTIONS,
  EXCLUSION_FIELD_OPTIONS,
  EXCLUSION_MATCH_OPTIONS,
  exclusionFieldLabel,
  exclusionMatchLabel,
  exclusionRuleStats,
  normalizeOllamaBaseUrl,
  normalizeSettings,
  parseRealtimeSeverity,
  realtimeLabel,
  realtimeSeverityLabel,
  realtimeSeveritySelection,
  wazuhSummary,
  aiLabel,
} from './model.js';

export async function mount(ctx) {
  const {root, signal, notify, setGuard} = ctx;
  let settings = null;
  let users = [];
  let dirty = false;
  const setDirty = value => { dirty = value; };
  const SETTINGS_PANELS = [
    ['wazuh', 'Wazuh Indexer', 'pulse'],
    ['realtime', 'Monitor realtime', 'refresh'],
    ['exclusions', 'Pengecualian', 'shield'],
    ['ai', 'AI Triage', 'spark'],
    ['intel', 'IP Intel & Live Enrich', 'search'],
    ['display', 'Tampilan', 'settings'],
    ['users', 'Manajemen Pengguna', 'cases'],
  ];
  let activePanel = 'wazuh';
  function showPanel(key) {
    if (!SETTINGS_PANELS.some(([k]) => k === key)) return;
    activePanel = key;
    for (const panel of root.querySelectorAll('[data-settings-panel]')) panel.hidden = panel.dataset.settingsPanel !== key;
    for (const link of root.querySelectorAll('[data-settings-tab]')) link.setAttribute('aria-current', link.dataset.settingsTab === key ? 'page' : 'false');
    const footer = root.querySelector('.settings-footer');
    if (footer) footer.hidden = key === 'users';
  }

  const collect = () => {
    const form = root.querySelector('#settings-form');
    if (!form) return null;
    const parsedSev = parseRealtimeSeverity(form.elements.realtime_severity?.value);
    const cleanedBaseUrl = normalizeOllamaBaseUrl(form.elements.ai_base_url.value);
    const data = {
      wazuh: {
        enabled: form.elements.wazuh_enabled.checked,
        indexer_url: form.elements.indexer_url.value.trim(),
        username: form.elements.username.value.trim(),
        index_pattern: form.elements.index_pattern.value.trim() || 'wazuh-alerts-*',
        verify_tls: form.elements.verify_tls.checked,
      },
      realtime: {
        enabled: form.elements.realtime_enabled.checked,
        interval_seconds: Number(form.elements.interval_seconds.value) || 30,
        mode: form.elements.realtime_mode.value,
        max_alerts: Number(form.elements.max_alerts.value) || 500,
        min_rule_level: parsedSev.min_rule_level,
        max_rule_level: parsedSev.max_rule_level,
      },
      ai: {
        enabled: form.elements.ai_enabled.checked,
        base_url: cleanedBaseUrl,
        model: form.elements.ai_model.value.trim(),
        timeout_seconds: Number(form.elements.ai_timeout_seconds.value) || 90,
      },
      intel: {
        web_url: (form.elements.intel_web_url?.value || '').trim().replace(/\/ip\/?$/i, '').replace(/\/+$/, '') || 'http://localhost:3001',
        sidecar_url: (form.elements.intel_sidecar_url?.value || '').trim(),
        sidecar_writeback: form.elements.intel_sidecar_writeback ? Boolean(form.elements.intel_sidecar_writeback.checked) : true,
      },
      ui: {sidebar_default: form.elements.sidebar_default.value},
    };
    const password = form.elements.password.value;
    if (password) data.wazuh.password = password;
    else if (form.elements.clear_password?.checked) data.wazuh.password = '';
    const abuseKey = form.elements.abuseipdb_api_key?.value || '';
    if (abuseKey) data.intel.abuseipdb_api_key = abuseKey;
    else if (form.elements.clear_abuseipdb_key?.checked) data.intel.abuseipdb_api_key = '';
    const vtKey = form.elements.virustotal_api_key?.value || '';
    if (vtKey) data.intel.virustotal_api_key = vtKey;
    else if (form.elements.clear_virustotal_key?.checked) data.intel.virustotal_api_key = '';
    return data;
  };

  const renderStatus = (message, kind = '') => {
    const slot = root.querySelector('#settings-status');
    if (!slot) return;
    slot.textContent = message;
    if (kind) slot.dataset.kind = kind;
    else delete slot.dataset.kind;
  };

  const renderAIStatus = (message, kind = '') => {
    const slot = root.querySelector('#ai-test-status');
    if (!slot) return;
    slot.textContent = message;
    if (kind) slot.dataset.kind = kind;
    else delete slot.dataset.kind;
  };

  const renderIntelStatus = (message, kind = '') => {
    const slot = root.querySelector('#intel-cache-status');
    if (!slot) return;
    slot.textContent = message;
    if (kind) slot.dataset.kind = kind;
    else delete slot.dataset.kind;
  };

  const renderSidecarStatus = (message, kind = '') => {
    const slot = root.querySelector('#intel-sidecar-status');
    if (!slot) return;
    slot.textContent = message;
    if (kind) slot.dataset.kind = kind;
    else delete slot.dataset.kind;
  };

  async function testIntelSidecar(button) {
    const urlInput = form?.elements?.intel_sidecar_url;
    const ipInput = root.querySelector('#intel-sidecar-ip');
    const sidecarUrl = String(urlInput?.value || '').trim();
    const ip = String(ipInput?.value || '8.8.8.8').trim() || '8.8.8.8';
    button.disabled = true;
    renderSidecarStatus('Menghubungi Sidecar IP Intel…');
    try {
      const result = await json('/api/intel/sidecar/test', {
        method: 'POST', headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({sidecar_url: sidecarUrl, ip}), signal,
      });
      if (!result.configured) {
        renderSidecarStatus(result.error || 'URL Sidecar IP Intel belum diatur.', 'error');
      } else if (result.connected && result.found) {
        const scorePart = result.abuse_score !== null && result.abuse_score !== undefined
          ? `skor ${Number(result.abuse_score)}%`
          : (result.reputation_source === 'cdn_edge' ? 'CDN Edge proxy' : 'tercatat');
        const ispPart = result.isp ? ` · ${result.isp}` : '';
        renderSidecarStatus(
          `Sidecar terhubung (${result.active_url}) · ditemukan di cache (${result.reputation_source || 'sidecar'}): ${scorePart}${ispPart}.`,
          'success',
        );
      } else if (result.connected) {
        renderSidecarStatus(
          `Sidecar terhubung (${result.active_url}) · IP ${ip} belum ada di cache (siap untuk Live Enrich).`,
          'success',
        );
      } else {
        renderSidecarStatus(result.error || 'Sidecar IP Intel tidak dapat dihubungi.', 'error');
      }
    } catch (error) {
      if (error.name !== 'AbortError') renderSidecarStatus(error.message, 'error');
    } finally {
      button.disabled = false;
    }
  }

  async function testIntelCache(button) {
    const input = root.querySelector('#intel-cache-ip');
    const ip = (input?.value || '').trim();
    if (!ip) { renderIntelStatus('Isi alamat IP yang ingin diuji.', 'error'); return; }
    button.disabled = true;
    renderIntelStatus('Membaca cache IP Intel (Neuropetra)…');
    try {
      const result = await json('/api/intel/cache/test', {
        method: 'POST', headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({ip}), signal,
      });
      if (!result.configured) {
        renderIntelStatus(result.error || 'URI database PC Intel (Remote) belum diatur di menu Database.', 'error');
      } else if (result.ok) {
        const checked = result.reputation_checked_at ? ` · diperiksa ${result.reputation_checked_at}` : '';
        const isp = result.isp ? ` · ${result.isp}` : '';
        renderIntelStatus(`Ditemukan di ${result.source_table || 'cache'}: skor AbuseIPDB ${Number(result.abuse_score)}%${isp}${checked}.`, 'success');
      } else {
        renderIntelStatus(result.error || `IP ${ip} tidak ditemukan di cache IP Intel.`, 'error');
      }
    } catch (error) {
      if (error.name !== 'AbortError') renderIntelStatus(error.message, 'error');
    } finally {
      button.disabled = false;
    }
  }

  async function testConnection(button) {
    const draft = collect();
    if (!draft) return;
    if (!draft.wazuh.indexer_url) { renderStatus('Isi URL Wazuh Indexer terlebih dahulu.', 'error'); return; }
    button.disabled = true;
    renderStatus('Menguji koneksi…');
    try {
      const result = await json('/api/settings/wazuh/test', {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({
          ...draft.wazuh,
          min_rule_level: draft.realtime.min_rule_level,
          max_rule_level: draft.realtime.max_rule_level,
        }),
        signal,
      });
      const sevLabel = realtimeSeverityLabel(draft.realtime);
      const count = Number.isInteger(result.count) ? ` · ${result.count.toLocaleString('id-ID')} alert (${sevLabel})` : '';
      renderStatus(`Terhubung${count}`, 'success');
    } catch (error) {
      if (error.name !== 'AbortError') renderStatus(error.message, 'error');
    } finally {
      button.disabled = false;
    }
  }

  async function testModel(button) {
    const draft = collect();
    if (!draft) return;
    if (!draft.ai.base_url) { renderAIStatus('Isi Base URL Ollama terlebih dahulu.', 'error'); return; }
    if (!draft.ai.model) { renderAIStatus('Isi nama model terlebih dahulu.', 'error'); return; }
    button.disabled = true;
    renderAIStatus('Memeriksa model di Ollama…');
    try {
      await json('/api/ai/test', {
        method: 'POST', headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({base_url: draft.ai.base_url, model: draft.ai.model}), signal,
      });
      renderAIStatus('Model tersedia di Ollama.', 'success');
    } catch (error) {
      if (error.name !== 'AbortError') renderAIStatus(error.message, 'error');
    } finally {
      button.disabled = false;
    }
  }

  function renderExclusionRows(data) {
    const rules = data.exclusions?.rules || [];
    if (!rules.length) {
      return '<p class="meta">Belum ada aturan pengecualian. Antrean Triage dan Statistik masih menampilkan semua alert.</p>';
    }
    return rules.map(rule => `
      <div class="split exclusion-rule" data-exclusion-control data-exclusion-id="${esc(rule.id)}" style="padding:var(--space-3);border:1px solid var(--border-subtle);border-radius:var(--radius-sm);align-items:center;gap:var(--space-3);flex-wrap:wrap;${rule.enabled ? '' : 'opacity:.62'}">
        <div style="min-width:0;flex:1 1 260px">
          <div style="display:flex;gap:var(--space-2);align-items:center;flex-wrap:wrap">
            <span class="badge neutral">${esc(exclusionFieldLabel(rule.field))}</span>
            <span class="badge neutral">${esc(exclusionMatchLabel(rule.match))}</span>
            ${rule.label ? `<span class="meta">${esc(rule.label)}</span>` : ''}
          </div>
          <div class="mono" style="margin-top:4px;word-break:break-all">${esc(rule.pattern)}</div>
        </div>
        <div style="display:flex;gap:var(--space-2);align-items:center;flex-wrap:wrap">
          <label class="checkbox-label meta"><input type="checkbox" data-action="toggle-exclusion" data-exclusion-id="${esc(rule.id)}" ${rule.enabled ? 'checked' : ''}> Aktif</label>
          <button class="button" type="button" data-action="delete-exclusion" data-exclusion-id="${esc(rule.id)}">${icon('delete')} Hapus</button>
        </div>
      </div>
    `).join('');
  }

  function render() {
    const data = settings;
    const wazuh = data.wazuh;
    const realtime = data.realtime;
    const ai = data.ai;
    const exclusions = data.exclusions || {enabled: true, rules: []};
    const exStats = exclusionRuleStats(data);
    root.innerHTML = `
      <header class="page-header">
        <div class="page-heading">
          <h1>Pengaturan</h1>
          <p class="page-description">Koneksi Wazuh, monitor, dan preferensi workspace.</p>
        </div>
      </header>

      <div class="settings-shell">
        <nav class="settings-nav" aria-label="Bagian pengaturan">
          ${SETTINGS_PANELS.map(([key, label, ico]) => `<button type="button" class="settings-nav-link" data-settings-tab="${key}" aria-current="${activePanel === key ? 'page' : 'false'}">${icon(ico)}<span>${esc(label)}</span></button>`).join('')}
        </nav>
        <div class="settings-content">
      <form id="settings-form" class="settings-layout" novalidate>
        <section class="form-section" data-settings-panel="wazuh" ${activePanel==='wazuh'?'':'hidden'}>
          <div class="split">
            <div>
              <h2 class="section-heading">Wazuh Indexer</h2>
              <p class="meta">Koneksi langsung ke Wazuh Indexer (OpenSearch API). Tes koneksi hanya menghitung alert pada indeks — tidak mengunduh atau menyimpan alert. Hanya level <strong>Medium ke atas</strong> (<span class="mono">rule.level ≥ 7</span>) yang dihitung dan nantinya diambil.</p>
            </div>
            <span class="badge ${wazuh.indexer_url ? (wazuh.enabled ? 'success' : 'warning') : 'neutral'}"><span class="status-dot"></span>${esc(wazuh.indexer_url ? (wazuh.enabled ? 'Dikonfigurasi' : 'Nonaktif') : 'Belum diatur')}</span>
          </div>

          <label class="checkbox-label"><input type="checkbox" name="wazuh_enabled" ${wazuh.enabled ? 'checked' : ''}> Aktifkan pengambilan alert dari Wazuh Indexer</label>

          <div class="form-grid">
            <div class="field">
              <label for="indexer-url">URL Indexer</label>
              <input class="input mono" id="indexer-url" name="indexer_url" type="url" inputmode="url" autocomplete="off" spellcheck="false" placeholder="https://wazuh.local:9200" value="${esc(wazuh.indexer_url)}">
              <span class="meta">Hanya http/https.</span>
            </div>
            <div class="field">
              <label for="index-pattern">Pola indeks</label>
              <input class="input mono" id="index-pattern" name="index_pattern" type="text" autocomplete="off" spellcheck="false" value="${esc(wazuh.index_pattern)}">
            </div>
            <div class="field">
              <label for="indexer-username">Username</label>
              <input class="input" id="indexer-username" name="username" type="text" autocomplete="off" spellcheck="false" value="${esc(wazuh.username)}">
            </div>
            <div class="field">
              <label for="indexer-password">Password</label>
              <input class="input" id="indexer-password" name="password" type="password" autocomplete="new-password" placeholder="${wazuh.password_set ? 'Tersimpan — biarkan kosong untuk mempertahankan' : 'Belum ada password'}">
              ${wazuh.password_set ? '<label class="checkbox-label meta"><input type="checkbox" name="clear_password"> Hapus password tersimpan</label>' : ''}
            </div>
          </div>

          <label class="checkbox-label"><input type="checkbox" name="verify_tls" ${wazuh.verify_tls ? 'checked' : ''}> Verifikasi sertifikat TLS</label>

          <div class="settings-actions">
            <button class="button" type="button" data-action="test-connection">${icon('pulse')} Tes koneksi</button>
            <span class="inline-status" id="settings-status" role="status"></span>
          </div>
        </section>

        <section class="form-section" data-settings-panel="realtime" ${activePanel==='realtime'?'':'hidden'}>
          <div class="split">
            <div>
              <h2 class="section-heading">Monitor realtime</h2>
              <p class="meta">Tarik alert sesuai ambang severity yang dipilih (default Medium, rule.level ≥ 7) dari Wazuh Indexer ke database aktif. Pilih mode: <strong>interval</strong> (setiap beberapa detik) atau <strong>harian</strong> (1× per 24 jam, dihitung dari pull terakhir).</p>
            </div>
          </div>
          <div class="form-grid">
            <div class="field">
              <label for="realtime-severity">Ambang severity</label>
              <select class="select" id="realtime-severity" name="realtime_severity">
                ${REALTIME_SEVERITY_OPTIONS.map(([val, label]) => `<option value="${esc(val)}" ${realtimeSeveritySelection(realtime) === val ? 'selected' : ''}>${esc(label)}</option>`).join('')}
              </select>
              <span class="meta">Pilih level severity alert yang akan ditarik dari Wazuh Indexer.</span>
            </div>
            <div class="field">
              <label for="realtime-mode">Mode pull</label>
              <select class="select" id="realtime-mode" name="realtime_mode">
                <option value="interval" ${realtime.mode === 'interval' ? 'selected' : ''}>Interval (detik)</option>
                <option value="daily" ${realtime.mode === 'daily' ? 'selected' : ''}>Harian (1× per 24 jam)</option>
              </select>
            </div>
            <div class="field">
              <label for="realtime-interval">Interval (hanya mode interval)</label>
              <select class="select" id="realtime-interval" name="interval_seconds" ${realtime.mode === 'daily' ? 'disabled' : ''}>
                ${[15, 30, 60, 120, 300].map(value => `<option value="${value}" ${realtime.interval_seconds === value ? 'selected' : ''}>${value} detik</option>`).join('')}
              </select>
            </div>
            <div class="field">
              <label for="realtime-max-alerts">Maksimal alert per pull</label>
              <input class="input" id="realtime-max-alerts" name="max_alerts" type="number" min="1" max="100000" step="1" value="${esc(realtime.max_alerts)}">
              <span class="meta">Batas dokumen yang ditarik dari Wazuh Indexer per siklus (1–100000).</span>
            </div>
            <div class="field">
              <span>Status tombol header</span>
              <label class="checkbox-label"><input type="checkbox" name="realtime_enabled" ${realtime.enabled ? 'checked' : ''}> Tampilkan monitor realtime aktif</label>
              <span class="meta">${esc(realtimeLabel(data))}</span>
            </div>
          </div>
        </section>

        <section class="form-section" data-settings-panel="exclusions" ${activePanel==='exclusions'?'':'hidden'}>
          <div class="split">
            <div>
              <h2 class="section-heading">Pengecualian kustom (Exclude)</h2>
              <p class="meta">Sembunyikan alert yang sudah diketahui dari <strong>Triage</strong>, <strong>Statistik</strong>, ringkasan, dan kandidat AI Triage. Alert tidak dihapus: bukti insiden dan ekspor yang memilih alert/insiden secara eksplisit tetap utuh. Pola memakai <span class="mono">*</span> (banyak karakter) dan <span class="mono">?</span> (satu karakter).</p>
            </div>
            <span class="badge ${exStats.active ? 'warning' : 'neutral'}"><span class="status-dot"></span>${exStats.active} aktif${exStats.inert ? ` · ${exStats.inert} nonaktif` : ''}</span>
          </div>

          <label class="checkbox-label"><input type="checkbox" name="exclusions_enabled" data-action="toggle-exclusions-enabled" ${exclusions.enabled ? 'checked' : ''}> Terapkan semua aturan pengecualian</label>

          <div class="stack" id="exclusion-list" data-exclusion-control style="margin-top:var(--space-3)">
            ${renderExclusionRows(data)}
          </div>

          <div class="form-grid" data-exclusion-control style="margin-top:var(--space-4);padding-top:var(--space-3);border-top:1px solid var(--border-subtle)">
            <div class="field">
              <label for="exclusion-field">Field</label>
              <select class="select" id="exclusion-field" name="exclusion_field">
                ${EXCLUSION_FIELD_OPTIONS.map(([val, label]) => `<option value="${esc(val)}">${esc(label)}</option>`).join('')}
              </select>
            </div>
            <div class="field">
              <label for="exclusion-match">Pencocokan</label>
              <select class="select" id="exclusion-match" name="exclusion_match">
                ${EXCLUSION_MATCH_OPTIONS.map(([val, label]) => `<option value="${esc(val)}">${esc(label)}</option>`).join('')}
              </select>
            </div>
            <div class="field" style="grid-column:1/-1">
              <label for="exclusion-pattern">Pola</label>
              <input class="input mono" id="exclusion-pattern" name="exclusion_pattern" type="text" autocomplete="off" spellcheck="false" placeholder="Contoh: */service/mbkm/logbook*">
              <span class="meta">Contoh: <span class="mono">*/service/mbkm/logbook*</span> untuk semua endpoint logbook MBKM, atau <span class="mono">/service/mbkm/logbook/total-verif</span> dengan mode persis sama.</span>
            </div>
          </div>
          <div class="settings-actions" data-exclusion-control>
            <button class="button primary" type="button" data-action="add-exclusion">${icon('plus')} Tambah pengecualian</button>
            <span class="inline-status" id="exclusion-status" role="status"></span>
          </div>

          <div class="field" data-exclusion-control style="margin-top:var(--space-4);padding-top:var(--space-3);border-top:1px solid var(--border-subtle)">
            <label for="exclusion-wazuh-query">Impor query Wazuh</label>
            <textarea class="input mono" id="exclusion-wazuh-query" name="exclusion_wazuh_query" rows="3" spellcheck="false" placeholder="not (data.url: (*/mhs/* or */repository/*) or syscheck.path: */var/www/vendor/*)"></textarea>
            <span class="meta">Tempel query <span class="mono">not (...)</span> dengan format <span class="mono">field: pola</span>. Setiap pola menjadi aturan glob/persis. Field yang didukung: data.url, data.srcip, agent.name, rule.description, data.referer, data.user_agent, data.status, syscheck.path, location, tenant.</span>
          </div>
          <div class="settings-actions" data-exclusion-control>
            <button class="button" type="button" data-action="import-exclusions">${icon('upload')} Impor dari query</button>
            <span class="inline-status" id="exclusion-import-status" role="status"></span>
          </div>
        </section>

        <section class="form-section" data-settings-panel="ai" ${activePanel==='ai'?'':'hidden'}>
          <div class="split">
            <div>
              <h2 class="section-heading">AI Triage</h2>
              <p class="meta">Klasifikasi True Positive / False Positive memakai model lokal lewat Ollama. Hanya field terstruktur yang sudah disanitasi yang dikirim; raw log, <span class="mono">data</span>, dan <span class="mono">full_log</span> tidak pernah dikirim. Bila model tidak tersedia, Arbiter memakai heuristik deterministik dan memberi label yang jelas.</p>
            </div>
            <span class="badge ${ai.enabled ? 'success' : 'neutral'}"><span class="status-dot"></span>${ai.enabled ? 'AI lokal aktif' : 'Heuristik lokal'}</span>
          </div>

          <label class="checkbox-label"><input type="checkbox" name="ai_enabled" ${ai.enabled ? 'checked' : ''}> Aktifkan klasifikasi AI lokal</label>

          <div class="form-grid">
            <div class="field">
              <label for="ai-base-url">Base URL Ollama</label>
              <input class="input mono" id="ai-base-url" name="ai_base_url" type="url" inputmode="url" autocomplete="off" spellcheck="false" placeholder="http://127.0.0.1:11434 atau http://192.168.x.x:11434" value="${esc(ai.base_url)}">
              <span class="meta">Mendukung loopback (localhost / 127.0.0.1 / ::1) dan IP jaringan lokal / LAN (192.168.x.x / 10.x.x.x / 172.16–31.x.x). Path <span class="mono">/api/generate</span> dibersihkan otomatis.</span>
            </div>
            <div class="field">
              <label for="ai-model">Model</label>
              <input class="input mono" id="ai-model" name="ai_model" type="text" autocomplete="off" spellcheck="false" value="${esc(ai.model)}">
              <span class="meta">Tag Ollama Hugging Face GGUF.</span>
            </div>
            <div class="field">
              <label for="ai-timeout">Timeout (detik)</label>
              <input class="input" id="ai-timeout" name="ai_timeout_seconds" type="number" min="10" max="180" step="1" value="${esc(ai.timeout_seconds)}">
            </div>
          </div>

          <div class="settings-actions">
            <button class="button" type="button" data-action="test-model">${icon('spark')} Tes model</button>
            <span class="inline-status" id="ai-test-status" role="status"></span>
          </div>
          <p class="meta">${esc(aiLabel(data))}</p>
        </section>

        <section class="form-section" data-settings-panel="intel" ${activePanel==='intel'?'':'hidden'}>
          <div class="split">
            <div>
              <h2 class="section-heading">IP Intel &amp; Live Enrich</h2>
              <p class="meta">Atur alamat web project <strong>IP Intel</strong> untuk tombol <em>Buka IP Intel ↗</em> di Triage, endpoint <strong>HTTP Sidecar (:8899)</strong>, serta kunci API AbuseIPDB &amp; VirusTotal untuk tombol <em>Live Enrich</em>. Hasil Live Enrich disimpan ke database aktif Arbiter dan dapat dikirim balik ke Sidecar. Profil <strong>PC Intel (Remote)</strong> di menu <a href="#/database">Database</a> tetap <strong>read-only</strong> — Arbiter tidak menulis ke Neuropetra.</p>
            </div>
            <span class="badge ${data.intel?.sidecar_url || data.intel?.abuseipdb_key_set || data.intel?.virustotal_key_set ? 'success' : 'neutral'}"><span class="status-dot"></span>${data.intel?.sidecar_url ? 'Sidecar + Live Enrich aktif' : (data.intel?.abuseipdb_key_set ? 'API Key tersimpan' : 'Sinkron DB IP Intel')}</span>
          </div>
          <div class="form-grid">
            <div class="field">
              <label for="intel-web-url">URL Web IP Intel</label>
              <input class="input mono" id="intel-web-url" name="intel_web_url" type="url" inputmode="url" autocomplete="off" spellcheck="false" placeholder="http://localhost:3001 atau http://192.168.x.x:3001" value="${esc(data.intel?.web_url || 'http://localhost:3001')}">
              <span class="meta">Tombol <strong>Buka IP Intel ↗</strong> di Triage akan membuka <span class="mono">${esc((data.intel?.web_url || 'http://localhost:3001').replace(/\/+$/, ''))}/ip/&lt;source_ip&gt;</span>.</span>
            </div>
            <div class="field">
              <label for="intel-sidecar-url">URL Sidecar IP Intel (HTTP /ip-intel, pisah koma untuk failover)</label>
              <input class="input mono" id="intel-sidecar-url" name="intel_sidecar_url" type="text" autocomplete="off" spellcheck="false" placeholder="http://127.0.0.1:8899, http://host.docker.internal:8899" value="${esc(data.intel?.sidecar_url || '')}">
              <label class="checkbox-label meta"><input type="checkbox" name="intel_sidecar_writeback" ${data.intel?.sidecar_writeback !== false ? 'checked' : ''}> Simpan hasil Live Enrich baru kembali ke Sidecar (<span class="mono">POST /ip-intel</span>)</label>
            </div>
            <div class="field">
              <label for="intel-abuse-key">AbuseIPDB API Key (opsional untuk Live Enrich)</label>
              <input class="input mono" id="intel-abuse-key" name="abuseipdb_api_key" type="password" autocomplete="new-password" placeholder="${data.intel?.abuseipdb_key_set ? 'Tersimpan terenkripsi — kosongkan untuk mempertahankan' : 'Isi API Key AbuseIPDB v2 (atau lewat .env ABUSEIPDB_API_KEY)'}">
              ${data.intel?.abuseipdb_key_set ? '<label class="checkbox-label meta"><input type="checkbox" name="clear_abuseipdb_key"> Hapus API Key tersimpan</label>' : '<span class="meta">Jika dikosongkan, Live Enrich akan memakai <span class="mono">ABUSEIPDB_API_KEY</span> di <span class="mono">.env</span> atau menarik cache langsung dari Sidecar / database PC Intel (Remote).</span>'}
            </div>
            <div class="field">
              <label for="intel-vt-key">VirusTotal API Key (opsional fallback)</label>
              <input class="input mono" id="intel-vt-key" name="virustotal_api_key" type="password" autocomplete="new-password" placeholder="${data.intel?.virustotal_key_set ? 'Tersimpan terenkripsi — kosongkan untuk mempertahankan' : 'Isi API Key VirusTotal v3 (atau lewat .env VIRUSTOTAL_API_KEY)'}">
              ${data.intel?.virustotal_key_set ? '<label class="checkbox-label meta"><input type="checkbox" name="clear_virustotal_key"> Hapus API Key VirusTotal tersimpan</label>' : '<span class="meta">Dipakai otomatis saat AbuseIPDB tidak mengembalikan skor (batas fallback 4 IP per batch).</span>'}
            </div>
          </div>
          <div class="settings-actions">
            <input class="input mono" id="intel-sidecar-ip" type="text" inputmode="decimal" autocomplete="off" spellcheck="false" value="8.8.8.8" aria-label="IP untuk menguji HTTP Sidecar" style="width:180px">
            <button class="button" type="button" data-action="test-intel-sidecar">${icon('search')} Tes Sidecar</button>
            <span class="inline-status" id="intel-sidecar-status" role="status"></span>
          </div>
          <div class="settings-actions" style="margin-top:8px;">
            <input class="input mono" id="intel-cache-ip" type="text" inputmode="decimal" autocomplete="off" spellcheck="false" value="8.8.8.8" aria-label="IP untuk menguji cache IP Intel" style="width:180px">
            <button class="button" type="button" data-action="test-intel-cache">${icon('search')} Tes cache Neuropetra</button>
            <span class="inline-status" id="intel-cache-status" role="status"></span>
          </div>
          <p class="meta">Tes cache hanya membaca database <strong>PC Intel (Remote)</strong> — tidak memanggil AbuseIPDB dan tidak menulis apa pun. Cocok untuk memastikan jalur reputasi IP sudah tersambung.</p>
          <p class="meta">Untuk mengatur koneksi PostgreSQL ke database project IP Intel, buka menu <a href="#/database">Database</a> lalu ubah URI pada profil <strong>PC Intel (Remote)</strong>. Gunakan alamat yang bisa dijangkau dari container Arbiter — mis. <span class="mono">127.0.0.1:5433</span> bila memakai jembatan socat, bukan nama host internal Docker seperti <span class="mono">postgres</span>.</p>
        </section>

        <section class="form-section" data-settings-panel="display" ${activePanel==='display'?'':'hidden'}>
          <h2 class="section-heading">Tampilan</h2>
          <div class="form-grid">
            <div class="field">
              <label for="sidebar-default">Sidebar saat dibuka</label>
              <select class="select" id="sidebar-default" name="sidebar_default">
                <option value="expanded" ${data.ui.sidebar_default === 'expanded' ? 'selected' : ''}>Terbuka</option>
                <option value="collapsed" ${data.ui.sidebar_default === 'collapsed' ? 'selected' : ''}>Tertutup</option>
              </select>
              <span class="meta">Berlaku sebagai preferensi awal; tombol di header tetap bisa menutup atau membuka kapan saja.</span>
            </div>
            <div class="field" style="grid-column:1/-1">
              <label>Tema warna</label>
              <div class="theme-picker" role="radiogroup" aria-label="Pilih tema warna">
                ${THEMES.map(([key, label, sw]) => `<button type="button" class="theme-option ${getTheme() === key ? 'active' : ''}" data-theme="${key}" aria-pressed="${getTheme() === key}" title="${esc(label)}"><span class="theme-dot" style="background:${sw}"></span>${esc(label)}</button>`).join('')}
              </div>
              <span class="meta">Berlaku seketika dan tersimpan pada akun Anda.</span>
            </div>
          </div>
        </section>

        <div class="settings-footer" ${activePanel==='users'?'hidden':''}>
          <span class="meta">${esc(wazuhSummary(data))}</span>
          <button class="button primary" type="submit">${icon('check')} Simpan pengaturan</button>
        </div>
      </form>

      <section class="form-section" id="user-management-section" data-settings-panel="users" ${activePanel==='users'?'':'hidden'}>
        <div class="split">
          <div>
            <h2 class="section-heading">Manajemen Pengguna (RBAC — Khusus Admin)</h2>
            <p class="meta">Kelola akun login Arbiter sesuai matriks RBAC PRD v1.3: <strong>Admin</strong> (akses penuh sistem, database, &amp; user), <strong>Director / Lead</strong> (Monitoring Dashboard, audit laporan insiden, kontrol prioritas backlog), dan <strong>Analyst (L1/L2)</strong> (klaim alert, perpanjang investigasi, isi verdict TP/FP/Benign, manage backlog, buat laporan insiden).</p>
          </div>
          <span class="badge neutral">${users.length} akun</span>
        </div>

        <div class="stack" id="user-list" style="margin-top:var(--space-3)">
          ${users.map(u => {
            const roleLabel = u.role === 'admin' ? 'Admin' : u.role === 'director' ? 'Director / Lead' : 'Analis';
            const roleClass = u.role === 'admin' ? 'warning' : u.role === 'director' ? 'info' : 'neutral';
            return `
            <div class="split" style="padding:var(--space-3);border:1px solid var(--border-subtle);border-radius:var(--radius-sm);align-items:center;gap:var(--space-3);flex-wrap:wrap" data-user-row="${esc(u.username)}">
              <div>
                <strong>${esc(u.display_name || u.username)}</strong>
                <span class="mono meta" style="margin-left:var(--space-2)">@${esc(u.username)}</span>
                <span class="badge ${roleClass}" style="margin-left:var(--space-2)">${roleLabel}</span>
              </div>
              <div style="display:flex;gap:var(--space-2);align-items:center;flex-wrap:wrap">
                <select class="select" data-user-role="${esc(u.username)}" aria-label="Role untuk ${esc(u.username)}" style="width:auto">
                  <option value="analyst" ${u.role === 'analyst' ? 'selected' : ''}>Analis (L1/L2)</option>
                  <option value="director" ${u.role === 'director' ? 'selected' : ''}>Director / Lead</option>
                  <option value="admin" ${u.role === 'admin' ? 'selected' : ''}>Admin</option>
                </select>
                <input class="input" type="password" data-user-password="${esc(u.username)}" placeholder="Password baru (opsional)" autocomplete="new-password" style="width:190px">
                <button class="button" type="button" data-action="update-user" data-username="${esc(u.username)}">Perbarui</button>
                <button class="button" type="button" data-action="delete-user" data-username="${esc(u.username)}">Hapus</button>
              </div>
            </div>
          `;}).join('') || '<p class="meta">Memuat daftar akun…</p>'}
        </div>

        <form id="user-create-form" class="stack" style="margin-top:var(--space-4);padding-top:var(--space-3);border-top:1px solid var(--border-subtle)" novalidate>
          <h3 class="section-heading" style="font-size:0.95rem">Tambah akun baru</h3>
          <div class="form-grid">
            <div class="field">
              <label for="new-user-username">Username</label>
              <input class="input mono" id="new-user-username" name="username" type="text" autocomplete="off" spellcheck="false" placeholder="analis1" required>
            </div>
            <div class="field">
              <label for="new-user-display">Nama tampilan</label>
              <input class="input" id="new-user-display" name="display_name" type="text" autocomplete="off" placeholder="Analis SOC 1">
            </div>
            <div class="field">
              <label for="new-user-role">Role</label>
              <select class="select" id="new-user-role" name="role">
                <option value="analyst" selected>Analyst (L1/L2) — Triage, Klaim, Verdict &amp; Laporan</option>
                <option value="director">Director / Lead — Monitoring Dashboard &amp; Audit Laporan</option>
                <option value="admin">Admin — Akses penuh konfigurasi, database, &amp; user</option>
              </select>
            </div>
            <div class="field">
              <label for="new-user-password">Password awal</label>
              <input class="input" id="new-user-password" name="password" type="password" autocomplete="new-password" placeholder="Minimal 6 karakter" required>
            </div>
          </div>
          <div class="settings-actions">
            <button class="button" type="submit">${icon('check')} Tambah pengguna</button>
            <span class="inline-status" id="user-mgmt-status" role="status"></span>
          </div>
        </form>
      </section>
        </div>
      </div>`;
  }

  async function refreshExclusions(body) {
    if (body?.settings) settings = normalizeSettings(body.settings);
    setDirty(false);
    render();
    showPanel('exclusions');
  }

  async function updateExclusion(ruleId, patch) {
    return json(`/api/settings/exclusions/${encodeURIComponent(ruleId)}`, {
      method: 'PUT', headers: {'Content-Type': 'application/json'},
      body: JSON.stringify(patch), signal,
    });
  }

  function exclusionErrorMessage(error) {
    if (error?.status === 404 || error?.status === 405) {
      return 'Endpoint pengecualian belum tersedia di server. Restart layanan Arbiter (atau build ulang container) agar kode terbaru aktif, lalu coba lagi.';
    }
    return error?.message || 'Gagal menyimpan aturan pengecualian.';
  }

  async function loadUsers() {
    try {
      const res = await json('/api/auth/users', {signal, timeout: 10000});
      if (Array.isArray(res?.users)) {
        users = res.users;
        if (settings) render();
      }
    } catch {
      /* Ignore if user endpoint not reachable in minimal mock */
    }
  }

  async function load() {
    try {
      const body = await json('/api/settings', {signal, timeout: 15000});
      settings = normalizeSettings(body.settings);
      setDirty(false);
      render();
      loadUsers();
    } catch (error) {
      if (error.name === 'AbortError') return;
      root.innerHTML = `<header class="page-header"><div class="page-heading"><h1>Pengaturan</h1></div></header>${errorState('Pengaturan belum dapat dimuat dari workspace lokal.')}`;
      root.querySelector('[data-action=retry]')?.addEventListener('click', () => { root.innerHTML = loadingRows(4); load(); }, {signal});
    }
  }

  root.addEventListener('input', event => {
    if (event.target.closest('[data-exclusion-control]')) return;
    if (event.target.closest('#settings-form')) setDirty(true);
  }, {signal});
  root.addEventListener('keydown', event => {
    if (event.key !== 'Enter' || !event.target.closest('[data-exclusion-control]') || event.target.matches('textarea')) return;
    event.preventDefault();
    if (event.target.id === 'exclusion-pattern') root.querySelector('[data-action=add-exclusion]')?.click();
  }, {signal});

  root.addEventListener('change', async event => {
    if (event.target.closest('[data-exclusion-control]')) {
      if (event.target.matches('[data-action=toggle-exclusion]')) {
        const ruleId = event.target.dataset.exclusionId;
        event.target.disabled = true;
        try {
          const body = await updateExclusion(ruleId, {enabled: event.target.checked});
          await refreshExclusions(body);
        } catch (error) {
          notify(exclusionErrorMessage(error), 'error');
          event.target.checked = !event.target.checked;
        } finally {
          if (event.target.isConnected) event.target.disabled = false;
        }
      } else if (event.target.matches('[data-action=toggle-exclusions-enabled]')) {
        event.target.disabled = true;
        try {
          const body = await json('/api/settings', {
            method: 'PUT',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify({exclusions: {enabled: event.target.checked}}),
            signal,
          });
          await refreshExclusions(body);
          notify(event.target.checked ? 'Pengecualian global diaktifkan.' : 'Pengecualian global dimatikan.', 'info');
        } catch (error) {
          notify(exclusionErrorMessage(error), 'error');
          event.target.checked = !event.target.checked;
        } finally {
          if (event.target.isConnected) event.target.disabled = false;
        }
      }
      return;
    }
    if (!event.target.closest('#settings-form')) return;
    setDirty(true);
    if (event.target.name === 'realtime_mode') {
      const interval = root.querySelector('#realtime-interval');
      if (interval) interval.disabled = event.target.value === 'daily';
    }
    if (event.target.name === 'realtime_enabled' || event.target.name === 'interval_seconds' || event.target.name === 'realtime_mode') {
      const draft = collect();
      if (draft) renderStatus(realtimeLabel(draft), '');
    }
  }, {signal});

  root.addEventListener('click', async event => {
    const themeBtn = event.target.closest('.theme-option[data-theme]');
    if (themeBtn) {
      const chosen = themeBtn.dataset.theme;
      const syncButtons = active => {
        for (const b of root.querySelectorAll('.theme-option[data-theme]')) {
          const on = b.dataset.theme === active;
          b.classList.toggle('active', on);
          b.setAttribute('aria-pressed', String(on));
        }
      };
      try {
        const saved = await saveAccountTheme(chosen, {signal});
        if (ctx.user) ctx.user.theme = saved.theme;
        syncButtons(saved.theme);
        notify(`Tema "${THEMES.find(([k]) => k === saved.theme)?.[1] || saved.theme}" disimpan ke akun Anda.`, 'success');
      } catch (err) {
        if (err.name !== 'AbortError') {
          syncButtons(getTheme());
          notify(err.message || 'Gagal menyimpan tema akun.', 'error');
        }
      }
      return;
    }
    const tab = event.target.closest('[data-settings-tab]');
    if (tab) { showPanel(tab.dataset.settingsTab); return; }
    const addExclusionButton = event.target.closest('[data-action=add-exclusion]');
    if (addExclusionButton) {
      const field = root.querySelector('#exclusion-field')?.value || 'url';
      const match = root.querySelector('#exclusion-match')?.value || 'glob';
      const input = root.querySelector('#exclusion-pattern');
      const pattern = (input?.value || '').trim();
      const statusSlot = root.querySelector('#exclusion-status');
      if (!pattern) {
        if (statusSlot) { statusSlot.textContent = 'Isi pola pengecualian terlebih dahulu.'; statusSlot.dataset.kind = 'error'; }
        input?.focus();
        return;
      }
      addExclusionButton.disabled = true;
      try {
        const body = await json('/api/settings/exclusions', {
          method: 'POST', headers: {'Content-Type': 'application/json'},
          body: JSON.stringify({field, match, pattern}), signal,
        });
        await refreshExclusions(body);
        notify(body.added === false ? 'Pola tersebut sudah ada di daftar pengecualian.' : 'Aturan pengecualian ditambahkan.', body.added === false ? 'info' : 'success');
      } catch (error) {
        if (error.name !== 'AbortError') {
          if (statusSlot) { statusSlot.textContent = exclusionErrorMessage(error); statusSlot.dataset.kind = 'error'; }
          else notify(exclusionErrorMessage(error), 'error');
        }
      } finally {
        if (addExclusionButton.isConnected) addExclusionButton.disabled = false;
      }
      return;
    }
    const importExclusionsButton = event.target.closest('[data-action=import-exclusions]');
    if (importExclusionsButton) {
      const textarea = root.querySelector('#exclusion-wazuh-query');
      const query = (textarea?.value || '').trim();
      const statusSlot = root.querySelector('#exclusion-import-status');
      if (!query) {
        if (statusSlot) { statusSlot.textContent = 'Tempel query Wazuh terlebih dahulu.'; statusSlot.dataset.kind = 'error'; }
        textarea?.focus();
        return;
      }
      importExclusionsButton.disabled = true;
      try {
        const body = await json('/api/settings/exclusions/import', {
          method: 'POST', headers: {'Content-Type': 'application/json'},
          body: JSON.stringify({query}), signal,
        });
        await refreshExclusions(body);
        notify(`${body.added_count || 0} aturan pengecualian diimpor.`, body.added_count ? 'success' : 'info');
      } catch (error) {
        if (error.name !== 'AbortError') {
          if (statusSlot) { statusSlot.textContent = exclusionErrorMessage(error); statusSlot.dataset.kind = 'error'; }
          else notify(exclusionErrorMessage(error), 'error');
        }
      } finally {
        if (importExclusionsButton.isConnected) importExclusionsButton.disabled = false;
      }
      return;
    }
    const deleteExclusionButton = event.target.closest('[data-action=delete-exclusion]');
    if (deleteExclusionButton) {
      const ruleId = deleteExclusionButton.dataset.exclusionId;
      if (!confirm('Hapus aturan pengecualian ini? Alert yang sebelumnya disembunyikan akan muncul lagi.')) return;
      deleteExclusionButton.disabled = true;
      try {
        const body = await json(`/api/settings/exclusions/${encodeURIComponent(ruleId)}`, {method: 'DELETE', signal});
        await refreshExclusions(body);
        notify('Aturan pengecualian dihapus.', 'info');
      } catch (error) {
        if (error.name !== 'AbortError') notify(exclusionErrorMessage(error), 'error');
      } finally {
        if (deleteExclusionButton.isConnected) deleteExclusionButton.disabled = false;
      }
      return;
    }
    const connectionButton = event.target.closest('[data-action=test-connection]');
    if (connectionButton) { await testConnection(connectionButton); return; }
    const modelButton = event.target.closest('[data-action=test-model]');
    if (modelButton) { await testModel(modelButton); return; }
    const intelCacheButton = event.target.closest('[data-action=test-intel-cache]');
    if (intelCacheButton) { await testIntelCache(intelCacheButton); return; }
    const intelSidecarButton = event.target.closest('[data-action=test-intel-sidecar]');
    if (intelSidecarButton) { await testIntelSidecar(intelSidecarButton); return; }
    const updateBtn = event.target.closest('[data-action=update-user]');
    if (updateBtn) {
      const uname = updateBtn.dataset.username;
      const roleEl = root.querySelector(`[data-user-role="${CSS.escape(uname)}"]`);
      const passEl = root.querySelector(`[data-user-password="${CSS.escape(uname)}"]`);
      const payload = {role: roleEl?.value || 'analyst'};
      if (passEl?.value) payload.password = passEl.value;
      updateBtn.disabled = true;
      try {
        await json(`/api/auth/users/${encodeURIComponent(uname)}`, {
          method: 'PUT', headers: {'Content-Type': 'application/json'}, body: JSON.stringify(payload), signal,
        });
        notify(`Akun @${uname} diperbarui.`, 'success');
        await loadUsers();
      } catch (err) {
        notify(err.message || 'Gagal memperbarui pengguna.', 'error');
      } finally {
        if (updateBtn.isConnected) updateBtn.disabled = false;
      }
      return;
    }
    const deleteBtn = event.target.closest('[data-action=delete-user]');
    if (deleteBtn) {
      const uname = deleteBtn.dataset.username;
      if (!confirm(`Hapus akun @${uname}?`)) return;
      deleteBtn.disabled = true;
      try {
        await json(`/api/auth/users/${encodeURIComponent(uname)}`, {method: 'DELETE', signal});
        notify(`Akun @${uname} dihapus.`, 'info');
        await loadUsers();
      } catch (err) {
        notify(err.message || 'Gagal menghapus pengguna.', 'error');
      } finally {
        if (deleteBtn.isConnected) deleteBtn.disabled = false;
      }
    }
  }, {signal});

  root.addEventListener('submit', async event => {
    event.preventDefault();
    if (event.target.id === 'user-create-form') {
      const form = event.target;
      const statusSlot = root.querySelector('#user-mgmt-status');
      const payload = {
        username: form.elements.username.value.trim(),
        display_name: form.elements.display_name.value.trim(),
        role: form.elements.role.value,
        password: form.elements.password.value,
      };
      try {
        await json('/api/auth/users', {
          method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify(payload), signal,
        });
        form.reset();
        notify(`Pengguna @${payload.username} berhasil ditambahkan.`, 'success');
        await loadUsers();
      } catch (err) {
        if (statusSlot) { statusSlot.textContent = err.message; statusSlot.dataset.kind = 'error'; }
        else notify(err.message, 'error');
      }
      return;
    }
    const draft = collect();
    if (!draft) return;
    if (draft.wazuh.indexer_url && !/^https?:\/\//i.test(draft.wazuh.indexer_url)) { renderStatus('URL harus diawali http:// atau https://.', 'error'); return; }
    const submit = root.querySelector('#settings-form button[type=submit]');
    submit.disabled = true;
    renderStatus('Menyimpan…');
    try {
      const body = await json('/api/settings', {
        method: 'PUT', headers: {'Content-Type': 'application/json'}, body: JSON.stringify(draft), signal,
      });
      settings = normalizeSettings(body.settings);
      setDirty(false);
      render();
      renderStatus('Pengaturan disimpan.', 'success');
      window.dispatchEvent(new CustomEvent('arbiter:settings-saved', {detail: settings}));
      notify('Pengaturan workspace disimpan.', 'success');
    } catch (error) {
      if (error.name !== 'AbortError') renderStatus(error.message, 'error');
    } finally {
      if (submit.isConnected) submit.disabled = false;
    }
  }, {signal});

  window.addEventListener('arbiter:theme-changed', event => {
    const active = event.detail?.theme || getTheme();
    for (const b of root.querySelectorAll('.theme-option[data-theme]')) {
      const on = b.dataset.theme === active;
      b.classList.toggle('active', on);
      b.setAttribute('aria-pressed', String(on));
    }
  }, {signal});

  setGuard?.(() => !dirty);
  root.innerHTML = loadingRows(4);
  await load();
  return () => {};
}
