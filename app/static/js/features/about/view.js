import { esc, icon, severity, defangText, bindTablistKeyboard } from '../../ui/primitives.js';
import { withParams } from '../../router.js';
import { tenantScope, tenantValues } from '../../state/scope.js';
import {
  ABOUT_PILLARS,
  ABOUT_STAGES,
  MOCK_TRIAGE_ROWS,
  ABOUT_GROUPS,
  ABOUT_FEATURES,
  SEVERITY_LEVELS,
  FORENSIC_POLICIES,
  ANALYST_SHORTCUTS,
  filterFeatures,
} from './model.js';

function pageHref(page, routeParams) {
  const params = new URLSearchParams();
  for (const tenant of tenantValues(tenantScope(routeParams))) {
    params.append('tenant', tenant);
  }
  return withParams(`/${page}`, params);
}

function renderStageMock(stage, state) {
  if (stage.id === 'intake') {
    return `
      <div class="about-mock">
        <div class="about-mock-head">
          <div class="about-mock-inline">
            <span class="badge neutral mono">tenant-lab</span>
            <span class="meta">host: <strong class="mono">web-app-01</strong></span>
          </div>
          <span class="badge neutral mono">Dissector aktif · SHA-256</span>
        </div>
        <div class="about-mock-grid">
          <div class="about-mock-card mono">
            <div class="about-mock-row">
              <span class="meta">rule.id: 31104</span>
              <span class="badge success">NEW</span>
            </div>
            <p>srcip: 198.51.100.42 → dstip: 203.0.113.15</p>
            <p class="meta">sha256:9f2c4a18…b41e</p>
          </div>
          <div class="about-mock-card mono">
            <div class="about-mock-row">
              <span class="meta">rule.id: 651 (active)</span>
              <span class="badge neutral">role=response</span>
            </div>
            <p>firewall-drop triggered for 198.51.100.42</p>
            <p class="meta">Dipisahkan dari hitungan pemicu</p>
          </div>
        </div>
        <div class="about-mock-dashed mono">
          <span class="meta">Event duplikat (sha256:9f2c4a18…b41e)</span>
          <span>Dilewati (1 skip)</span>
        </div>
      </div>
    `;
  }

  if (stage.id === 'triage') {
    return `
      <div class="about-mock">
        <div class="about-mock-head">
          <div class="about-mock-inline">
            <span class="badge neutral mono">Cutoff: 17:00 WIB</span>
            <span class="meta">Klik atau <kbd class="about-kbd">Shift+Click</kbd> baris</span>
          </div>
          <span class="mono num about-accent-text">${state.selectedAlerts.size} dipilih (Set)</span>
        </div>
        <div class="about-mock-list">
          ${MOCK_TRIAGE_ROWS.map((row, idx) => {
            const checked = state.selectedAlerts.has(row.id);
            return `
              <button type="button" class="about-mock-triage-row ${checked ? 'is-selected' : ''}" data-mock-row="${idx}" aria-pressed="${checked}">
                <span class="about-mock-check" aria-hidden="true">${checked ? icon('check') : ''}</span>
                <span class="mono meta about-row-id">${esc(row.id)}</span>
                <span class="about-row-rule">${esc(row.rule)}</span>
                <span class="mono meta">${esc(row.ip)}</span>
                ${severity(row.level)}
                <span class="badge neutral">${esc(row.intel)}</span>
                ${row.lockTp ? '<span class="badge medium mono">lock_tp</span>' : ''}
              </button>
            `;
          }).join('')}
        </div>
      </div>
    `;
  }

  if (stage.id === 'incidents') {
    return `
      <div class="about-mock">
        <div class="about-mock-head">
          <div class="about-mock-inline">
            <strong class="mono">CASE-LAB-014</strong>
            <span class="badge neutral mono">tenant-lab (terkunci)</span>
          </div>
          <span class="badge medium">Dalam investigasi</span>
        </div>
        <div class="about-mock-grid three">
          <div class="about-mock-card">
            <span class="meta">Alert terhubung</span>
            <strong class="num">4 alert</strong>
            <span class="meta">Host: web-app-01</span>
          </div>
          <div class="about-mock-card">
            <span class="meta">Status review alert</span>
            <strong>3 direview · 1 antrean</strong>
            <span class="meta">Terpisah dari status kasus</span>
          </div>
          <div class="about-mock-card">
            <span class="meta">Indikator utama</span>
            <strong class="mono">198.51.100.42</strong>
            <span class="meta">Belum ada cache</span>
          </div>
        </div>
        <div class="about-mock-card">
          <strong>Catatan kronologi analis</strong>
          <p class="meta">Korelasi lonjakan autentikasi gagal pada <span class="mono">web-app-01</span> diikuti rule <span class="mono">651</span> (<span class="mono">role=response</span>) pada pukul 16:42 WIB.</p>
        </div>
      </div>
    `;
  }

  if (stage.id === 'reports') {
    const masked = state.redactEnabled;
    const rawIp = '198.51.100.42';
    const rawUrl = 'https://lab.example.invalid/login';
    const ipText = masked ? defangText(rawIp) : rawIp;
    const urlText = masked ? defangText(rawUrl) : rawUrl;
    const formats = ['CSV', 'JSON', 'Markdown', 'HTML Report', 'PDF / Print'];
    return `
      <div class="about-mock">
        <div class="about-mock-head">
          <div class="about-mock-inline">
            ${formats.map(fmt => `<span class="badge neutral mono">${esc(fmt)}</span>`).join('')}
          </div>
          <label class="checkbox-label about-inline-check">
            <input type="checkbox" id="about-toggle-redact" ${masked ? 'checked' : ''}>
            <span>Defang &amp; samarkan</span>
          </label>
        </div>
        <div class="about-mock-card">
          <div class="about-mock-row">
            <strong>Pratinjau Output</strong>
            <span id="about-redact-badge" class="badge ${masked ? 'medium' : 'neutral'}">${masked ? 'Versi tersamarkan—tinjau sebelum dibagikan' : 'Mode asli internal'}</span>
          </div>
          <pre id="about-redact-pre" class="about-mock-pre mono">tenant: tenant-lab | host: web-app-01
source: ${esc(ipText)}
target: ${esc(urlText)}</pre>
        </div>
      </div>
    `;
  }

  const bars = [
    { label: 'Medium 7–11', pct: 68, count: '142', cls: 'medium' },
    { label: 'High 12–14', pct: 42, count: '88', cls: 'high' },
    { label: 'Critical 15+', pct: 18, count: '37', cls: 'critical' },
  ];
  return `
    <div class="about-mock">
      <div class="about-mock-grid">
        <div class="about-mock-card">
          <div class="about-mock-row">
            <strong>Pivot Severity (tenant-lab)</strong>
            <span class="meta mono">User Review aktif</span>
          </div>
          <div class="about-bars">
            ${bars.map(bar => `
              <div class="about-bar-item">
                <div class="about-mock-row mono meta">
                  <span>${esc(bar.label)}</span>
                  <span class="num">${esc(bar.count)}</span>
                </div>
                <div class="about-bar-track">
                  <div class="about-bar-fill ${bar.cls}" style="width:${bar.pct}%"></div>
                </div>
              </div>
            `).join('')}
          </div>
        </div>
        <div class="about-mock-stack">
          <div class="about-mock-card">
            <strong>Rumus Query Wazuh</strong>
            <code class="about-mock-code mono">rule.level:&gt;=12 AND agent.name:"web-app-01"</code>
          </div>
          <div class="about-mock-card about-mock-row">
            <div>
              <strong>Pemeliharaan Database</strong>
              <p class="meta">Pratinjau dry-run wajib sebelum eksekusi</p>
            </div>
            <span class="badge medium mono">Admin</span>
          </div>
        </div>
      </div>
    </div>
  `;
}

export async function mount(ctx) {
  const { root, route, signal } = ctx;
  const state = {
    stageIndex: 0,
    selectedAlerts: new Set(['A-101']),
    lastRowIdx: 0,
    redactEnabled: true,
    activeGroup: 'Semua',
    searchQuery: '',
  };

  function renderStages() {
    const tabsEl = root.querySelector('#about-stage-tabs');
    const panelEl = root.querySelector('#about-stage-panel');
    const counterEl = root.querySelector('#about-stage-counter');
    const prevBtn = root.querySelector('#about-stage-prev');
    const nextBtn = root.querySelector('#about-stage-next');
    if (!tabsEl || !panelEl) return;

    if (!tabsEl.children.length) {
      tabsEl.innerHTML = ABOUT_STAGES.map((stage, idx) => {
        const active = idx === state.stageIndex;
        return `<button type="button" class="tab" role="tab" id="about-stage-tab-${esc(stage.id)}" aria-controls="about-stage-panel" aria-selected="${active}" tabindex="${active ? '0' : '-1'}" data-stage-idx="${idx}">${esc(stage.short)}</button>`;
      }).join('');
    } else {
      for (const tabBtn of tabsEl.querySelectorAll('[role="tab"]')) {
        const active = Number(tabBtn.dataset.stageIdx) === state.stageIndex;
        tabBtn.setAttribute('aria-selected', String(active));
        tabBtn.setAttribute('tabindex', active ? '0' : '-1');
      }
    }

    const current = ABOUT_STAGES[state.stageIndex];
    panelEl.setAttribute('role', 'tabpanel');
    panelEl.setAttribute('aria-labelledby', `about-stage-tab-${current.id}`);
    if (counterEl) counterEl.textContent = `${state.stageIndex + 1} / ${ABOUT_STAGES.length}`;
    if (prevBtn) prevBtn.disabled = state.stageIndex === 0;
    if (nextBtn) nextBtn.disabled = state.stageIndex === ABOUT_STAGES.length - 1;

    panelEl.innerHTML = `
      <div class="about-stage-body">
        <div class="about-stage-copy">
          <h3>${esc(current.title)}</h3>
          <p class="meta">${esc(current.description)}</p>
          <div class="about-route-chips">
            ${current.routes
              .map(
                page =>
                  `<a class="about-route-chip mono" href="${esc(pageHref(page, route.params))}">#/${esc(page)}</a>`
              )
              .join('')}
          </div>
        </div>
        ${renderStageMock(current, state)}
      </div>
    `;
  }

  function updateRedactPreview() {
    const badge = root.querySelector('#about-redact-badge');
    const pre = root.querySelector('#about-redact-pre');
    if (!badge || !pre) {
      renderStages();
      return;
    }
    const masked = state.redactEnabled;
    const rawIp = '198.51.100.42';
    const rawUrl = 'https://lab.example.invalid/login';
    badge.className = `badge ${masked ? 'medium' : 'neutral'}`;
    badge.textContent = masked ? 'Versi tersamarkan—tinjau sebelum dibagikan' : 'Mode asli internal';
    pre.textContent = `tenant: tenant-lab | host: web-app-01\nsource: ${masked ? defangText(rawIp) : rawIp}\ntarget: ${masked ? defangText(rawUrl) : rawUrl}`;
  }

  function renderFeatures() {
    const pillsEl = root.querySelector('#about-group-pills');
    const gridEl = root.querySelector('#about-feature-results');
    const countEl = root.querySelector('#about-feature-count');
    if (!pillsEl || !gridEl) return;

    pillsEl.innerHTML = ABOUT_GROUPS.map(group => {
      const count =
        group === 'Semua'
          ? ABOUT_FEATURES.length
          : ABOUT_FEATURES.filter(item => item.group === group).length;
      const active = state.activeGroup === group;
      return `<button type="button" class="button about-group-pill" data-about-group="${esc(group)}" aria-pressed="${active}">${esc(group)} <span class="mono num">(${count})</span></button>`;
    }).join('');

    const filtered = filterFeatures(ABOUT_FEATURES, {
      group: state.activeGroup,
      query: state.searchQuery,
    });
    if (countEl) countEl.textContent = `${filtered.length} ditampilkan`;

    if (!filtered.length) {
      gridEl.innerHTML = `
        <div class="about-feature-empty">
          <strong>Tidak ada destinasi yang cocok</strong>
          <p class="meta">Coba kata kunci lain atau pilih grup Semua.</p>
        </div>
      `;
      return;
    }

    gridEl.innerHTML = filtered
      .map(
        item => `
        <a class="about-feature-card" href="${esc(pageHref(item.page, route.params))}">
          <div class="about-feature-head">
            <div class="about-feature-title-wrap">
              <strong>${esc(item.title)}</strong>
              <span class="mono meta">#/${esc(item.page)}</span>
            </div>
            <div class="about-feature-badges">
              ${item.admin ? '<span class="badge medium mono">Admin</span>' : ''}
              <span class="badge neutral">${esc(item.group)}</span>
            </div>
          </div>
          <p class="meta">${esc(item.description)}</p>
        </a>
      `
      )
      .join('');
  }

  root.innerHTML = `
    <div class="about-page">
      <section class="about-hero" aria-labelledby="about-heading">
        <div class="about-hero-top">
          <div class="about-hero-copy">
            <div class="about-brand-row">
              <div class="about-mark" aria-hidden="true">
                <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5">
                  <path d="m4 19 8-15 8 15M7 14h10M12 4v17M7 21h10"/>
                </svg>
              </div>
              <div>
                <h1 id="about-heading">Tentang Arbiter</h1>
                <p class="page-description">Investigation Desk · Airgapped Wazuh SIEM Telemetry</p>
              </div>
            </div>
            <p class="meta about-lead">
              Meja investigasi forensik lokal untuk meninjau, mengelompokkan, dan mendokumentasikan alert Wazuh tanpa ketergantungan layanan cloud eksternal. Setiap keputusan analis mempertahankan jejak bukti, batas tenant, dan pemisahan status review dari penyelesaian kasus.
            </p>
          </div>
          <div class="page-actions">
            <a class="button primary" href="${esc(pageHref('triage', route.params))}">${icon('inbox')} Buka Triage</a>
            <a class="button" href="${esc(pageHref('pull', route.params))}">${icon('upload')} Ambil Alert</a>
          </div>
        </div>
        <div class="about-pillars">
          ${ABOUT_PILLARS.map(
            pillar => `
            <article class="about-pillar">
              <div class="about-pillar-head">
                <span class="about-pillar-icon">${icon(pillar.icon)}</span>
                <strong>${esc(pillar.title)}</strong>
              </div>
              <p class="meta">${esc(pillar.description)}</p>
            </article>
          `
          ).join('')}
        </div>
      </section>

      <section class="about-card" aria-labelledby="about-workflow-heading">
        <div class="about-card-head">
          <div>
            <h2 id="about-workflow-heading">Alur Investigasi Interaktif</h2>
            <p class="meta">Lima tahap operasional Arbiter beserta simulasi antarmuka berbasis data sintetis (RFC 5737).</p>
          </div>
          <div class="about-stage-nav">
            <button type="button" class="button" id="about-stage-prev">← Sebelumnya</button>
            <span class="mono num meta" id="about-stage-counter">1 / ${ABOUT_STAGES.length}</span>
            <button type="button" class="button" id="about-stage-next">Berikutnya →</button>
          </div>
        </div>
        <div class="about-stage-tabs-wrap">
          <div class="tabs" id="about-stage-tabs" role="tablist" aria-label="Tahap investigasi"></div>
        </div>
        <div class="about-card-body" id="about-stage-panel"></div>
      </section>

      <section class="about-card" aria-labelledby="about-map-heading">
        <div class="about-card-head about-map-head">
          <div>
            <h2 id="about-map-heading">Peta Fitur (14 Destinasi)</h2>
            <p class="meta">Seluruh halaman aktif di 5 grup navigasi sidebar. Rute Sistem dibatasi khusus peran Admin.</p>
          </div>
          <div class="search-field about-feature-search">
            <label class="sr-only" for="about-feature-search">Cari halaman, fitur, atau rute</label>
            ${icon('search')}
            <input
              type="search"
              id="about-feature-search"
              placeholder="Cari halaman, fitur, atau rute…"
              autocomplete="off"
              spellcheck="false"
            >
          </div>
        </div>
        <div class="about-map-filters">
          <div class="about-group-pills" id="about-group-pills"></div>
          <span class="mono num meta" id="about-feature-count">${ABOUT_FEATURES.length} ditampilkan</span>
        </div>
        <div class="about-feature-grid" id="about-feature-results"></div>
      </section>

      <section class="about-ref-grid" aria-label="Skala severity, kebijakan forensik, dan shortcut analis">
        <article class="about-card">
          <div class="about-card-head">
            <div>
              <h2>Skala Severity &amp; Kebijakan Forensik</h2>
              <p class="meta">Acuan klasifikasi alert Wazuh dan standar pelaporan internal.</p>
            </div>
          </div>
          <div class="about-card-body about-stack">
            <div class="about-severity-grid">
              ${SEVERITY_LEVELS.map(
                item => `
                <div class="about-severity-item">
                  ${severity(item.key)}
                  <span class="mono num meta">${esc(item.range)}</span>
                </div>
              `
              ).join('')}
            </div>
            <ul class="about-policy-list">
              ${FORENSIC_POLICIES.map(
                policy => `
                <li>
                  <strong>${esc(policy.title)}</strong>
                  <p class="meta">${esc(policy.detail)}</p>
                </li>
              `
              ).join('')}
            </ul>
          </div>
        </article>

        <article class="about-card">
          <div class="about-card-head">
            <div>
              <h2>Shortcut &amp; Ergonomi Analis</h2>
              <p class="meta">Pola interaksi cepat untuk triase bervolume tinggi tanpa kehilangan konteks filter.</p>
            </div>
          </div>
          <div class="about-card-body">
            <ul class="about-shortcut-list">
              ${ANALYST_SHORTCUTS.map(
                item => `
                <li>
                  <div>
                    <strong>${esc(item.title)}</strong>
                    <p class="meta">${esc(item.description)}</p>
                  </div>
                  <kbd class="about-kbd mono">${esc(item.key)}</kbd>
                </li>
              `
              ).join('')}
            </ul>
          </div>
        </article>
      </section>
    </div>
  `;

  renderStages();
  renderFeatures();
  bindTablistKeyboard(root.querySelector('#about-stage-tabs'), { signal });

  root.addEventListener(
    'click',
    event => {
      const stageTab = event.target.closest('[data-stage-idx]');
      if (stageTab) {
        state.stageIndex = Number(stageTab.dataset.stageIdx);
        renderStages();
        return;
      }

      if (event.target.closest('#about-stage-prev')) {
        if (state.stageIndex > 0) {
          state.stageIndex -= 1;
          renderStages();
        }
        return;
      }

      if (event.target.closest('#about-stage-next')) {
        if (state.stageIndex < ABOUT_STAGES.length - 1) {
          state.stageIndex += 1;
          renderStages();
        }
        return;
      }

      const mockRow = event.target.closest('[data-mock-row]');
      if (mockRow) {
        event.preventDefault();
        const idx = Number(mockRow.dataset.mockRow);
        if (event.shiftKey) {
          const [lo, hi] = [Math.min(state.lastRowIdx, idx), Math.max(state.lastRowIdx, idx)];
          for (let i = lo; i <= hi; i += 1) {
            state.selectedAlerts.add(MOCK_TRIAGE_ROWS[i].id);
          }
        } else {
          const id = MOCK_TRIAGE_ROWS[idx].id;
          if (state.selectedAlerts.has(id)) state.selectedAlerts.delete(id);
          else state.selectedAlerts.add(id);
          state.lastRowIdx = idx;
        }
        renderStages();
        return;
      }

      const groupBtn = event.target.closest('[data-about-group]');
      if (groupBtn) {
        state.activeGroup = groupBtn.dataset.aboutGroup;
        renderFeatures();
      }
    },
    { signal }
  );

  root.addEventListener(
    'change',
    event => {
      if (event.target.id === 'about-toggle-redact') {
        state.redactEnabled = Boolean(event.target.checked);
        updateRedactPreview();
      }
    },
    { signal }
  );

  root.addEventListener(
    'input',
    event => {
      if (event.target.id === 'about-feature-search') {
        state.searchQuery = event.target.value;
        renderFeatures();
      }
    },
    { signal }
  );
}
