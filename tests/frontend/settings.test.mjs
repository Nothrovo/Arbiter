import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
const root = new URL('../../', import.meta.url);

test('settings model normalizes partial payloads and enforces safe bounds', async () => {
  const {
    REALTIME_SEVERITY_OPTIONS,
    normalizeSettings,
    parseRealtimeSeverity,
    realtimeLabel,
    realtimeSeverityLabel,
    realtimeSeveritySelection,
    wazuhSummary,
  } = await import('../../app/static/js/features/settings/model.js');
  const defaults = normalizeSettings(null);
  assert.equal(defaults.wazuh.index_pattern, 'wazuh-alerts-*');
  assert.equal(defaults.realtime.interval_seconds, 30);
  assert.equal(defaults.realtime.min_rule_level, 7);
  assert.equal(defaults.realtime.max_rule_level, null);
  assert.equal(defaults.ui.sidebar_default, 'expanded');
  assert.equal(defaults.wazuh.verify_tls, true);

  assert.deepEqual(
    REALTIME_SEVERITY_OPTIONS.map(([val]) => val),
    ['0-6', '7-11', '12-14', '15', '0'],
  );
  assert.deepEqual(parseRealtimeSeverity('0-6'), {selection: '0-6', min_rule_level: 0, max_rule_level: 6});
  assert.deepEqual(parseRealtimeSeverity('7-11'), {selection: '7-11', min_rule_level: 7, max_rule_level: 11});
  assert.deepEqual(parseRealtimeSeverity('12-14'), {selection: '12-14', min_rule_level: 12, max_rule_level: 14});
  assert.deepEqual(parseRealtimeSeverity('15'), {selection: '15', min_rule_level: 15, max_rule_level: null});
  assert.deepEqual(parseRealtimeSeverity('0'), {selection: '0', min_rule_level: 0, max_rule_level: null});
  assert.equal(realtimeSeveritySelection({min_rule_level: 12, max_rule_level: 14}), '12-14');
  assert.match(realtimeSeverityLabel({min_rule_level: 0, max_rule_level: 6}), /Low \(rule\.level 0–6\)/);

  const merged = normalizeSettings({wazuh: {indexer_url: 'https://wazuh.lab:9200', enabled: true}, realtime: {enabled: true, interval_seconds: 900}, ui: {sidebar_default: 'hidden'}});
  assert.equal(merged.wazuh.indexer_url, 'https://wazuh.lab:9200');
  assert.equal(merged.wazuh.enabled, true);
  assert.equal(merged.realtime.interval_seconds, 30, 'out-of-range interval falls back to 30');
  assert.equal(merged.ui.sidebar_default, 'expanded', 'unknown sidebar preference falls back');
  assert.match(realtimeLabel(merged), /pull setiap 30 detik/);
  assert.match(wazuhSummary(merged), /wazuh-alerts-\*/);

  assert.match(wazuhSummary(normalizeSettings(null)), /belum dikonfigurasi/i);
  assert.match(realtimeLabel(normalizeSettings(null)), /nonaktif/);
  // Daily mode labels distinctly from interval mode.
  assert.match(realtimeLabel({realtime: {enabled: true, mode: 'daily'}}), /24 jam/);
});

test('settings page exposes Wazuh Indexer credentials, realtime, and sidebar preference', () => {
  const html = readFileSync(new URL('app/index.html', root), 'utf8');
  assert.match(html, /data-page="settings" href="#\/settings"/);
  assert.match(html, /id="realtime-toggle"[^>]*aria-pressed="false"/);
  const view = readFileSync(new URL('app/static/js/features/settings/view.js', root), 'utf8');
  assert.match(view, /\/api\/settings\/wazuh\/test/);
  assert.match(view, /type="password"/);
  assert.match(view, /name="sidebar_default"/);
  assert.match(view, /name="interval_seconds"/);
  assert.match(view, /name="realtime_severity"/);
  assert.match(view, /rule\.level ≥ 7/);
  assert.match(view, /arbiter:settings-saved/);
  const router = readFileSync(new URL('app/static/js/router.js', root), 'utf8');
  assert.match(router, /'settings'/);
});

test('theme picker ignores clicks outside theme buttons even though <html> carries data-theme', () => {
  const view = readFileSync(new URL('app/static/js/features/settings/view.js', root), 'utf8');
  const shell = readFileSync(new URL('app/index.html', root), 'utf8');
  assert.match(shell, /document\.documentElement\.setAttribute\('data-theme',t\)/, 'shell stores the active theme on <html>');
  assert.doesNotMatch(view, /closest\('\[data-theme\]'\)/, 'bare [data-theme] would match the <html> ancestor on any click');
  assert.match(view, /closest\('\.theme-option\[data-theme\]'\)/);
  assert.match(view, /querySelectorAll\('\.theme-option\[data-theme\]'\)/);
});

test('exclusion rules normalize defensively and expose labels for the settings panel', async () => {
  const {normalizeSettings, exclusionFieldLabel, exclusionMatchLabel, exclusionRuleStats} =
    await import('../../app/static/js/features/settings/model.js');
  const defaults = normalizeSettings(null);
  assert.deepEqual(defaults.exclusions, {enabled: true, rules: []});
  const merged = normalizeSettings({
    exclusions: {
      enabled: false,
      rules: [
        {id: 'rule-1', field: 'url', match: 'glob', pattern: '*/service/mbkm/logbook*', enabled: true},
        {field: 'source_ip', match: 'exact', pattern: '', enabled: true},
        null,
      ],
    },
  });
  assert.equal(merged.exclusions.enabled, false);
  assert.equal(merged.exclusions.rules.length, 1, 'blank patterns are dropped');
  assert.equal(merged.exclusions.rules[0].pattern, '*/service/mbkm/logbook*');
  assert.equal(exclusionFieldLabel('syscheck_path'), 'Syscheck path');
  assert.match(exclusionMatchLabel('glob'), /Glob/);
  assert.deepEqual(exclusionRuleStats({exclusions: {enabled: true, rules: [
    {field: 'url', pattern: 'a', enabled: true},
    {field: 'url', pattern: 'b', enabled: false},
  ]}}), {total: 2, active: 1, inert: 1});
  const view = readFileSync(new URL('app/static/js/features/settings/view.js', root), 'utf8');
  assert.match(view, /data-settings-panel="exclusions"/);
  assert.match(view, /\/api\/settings\/exclusions\/import/);
  assert.match(view, /data-action="add-exclusion"/);
  assert.match(view, /Pengecualian kustom/);
  assert.match(view, /exclusionErrorMessage/);
  assert.match(view, /Restart layanan Arbiter/);
});

test('router resolves the settings, wazuh-queries, and error-codes destinations and rejects unknown pages', async () => {
  const {parseRoute} = await import('../../app/static/js/router.js');
  const {buildWazuhQueries} = await import('../../app/static/js/features/wazuh-queries/model.js');
  const {ERROR_CODES, ERROR_CODE_SECTIONS, filterErrorCodeSections} = await import('../../app/static/js/features/error-codes/model.js');
  assert.equal(parseRoute('#/settings?tenant=all').page, 'settings');
  assert.equal(parseRoute('#/wazuh-queries?tenant=all').page, 'wazuh-queries');
  assert.equal(parseRoute('#/error-codes?tenant=all').page, 'error-codes');
  assert.equal(parseRoute('#/settings-does-not-exist').page, 'not-found');
  const built = buildWazuhQueries({severity: '7-11', agent_name: 'web-01', keyword: '/etc/hosts'});
  assert.match(built.dql, /rule\.level >= 7 and rule\.level <= 11/);
  assert.match(built.dql, /agent\.name : "web-01"/);
  assert.match(built.dsl, /"rule\.level"/);
  assert.match(built.curl, /wazuh-alerts-\*/);
  assert.ok(ERROR_CODES.length >= 90);
  assert.ok(ERROR_CODE_SECTIONS.every(sec => sec.group !== 'soc'), 'Wazuh rules removed');
  const cpanelSections = filterErrorCodeSections(ERROR_CODE_SECTIONS, {category: 'vendor', q: 'cpanel'});
  const cpanelTable = cpanelSections.find(sec => sec.id === 'vendor-cpanel');
  assert.ok(cpanelTable, 'cPanel has its own dedicated table section');
  assert.equal(cpanelTable.title, 'cPanel');
  assert.equal(cpanelTable.items[0].code, '508');
});

test('garnet is the default palette, dark/light themes remain available, and utility bar binds theme to account', async () => {
  const {DEFAULT_THEME, THEMES, getTheme, normalizeTheme} = await import('../../app/static/js/ui/theme.js');
  assert.equal(DEFAULT_THEME, 'garnet');
  assert.equal(getTheme(), 'garnet');
  assert.equal(normalizeTheme('unknown-theme'), 'garnet');
  assert.equal(normalizeTheme('DARK'), 'dark');
  assert.equal(normalizeTheme('light'), 'light');
  assert.deepEqual(THEMES.slice(0, 3).map(([key]) => key), ['garnet', 'dark', 'light']);

  const tokensCss = readFileSync(new URL('app/static/styles/tokens.css', root), 'utf8');
  for (const hex of ['#FBE6E8', '#E8939C', '#B8283F', '#7A1027', '#330511']) {
    assert.ok(tokensCss.includes(hex), `tokens.css includes Garnet color ${hex}`);
  }

  const themesCss = readFileSync(new URL('app/static/styles/themes.css', root), 'utf8');
  assert.match(themesCss, /html\[data-theme="garnet"\]/);
  assert.match(themesCss, /html\[data-theme="dark"\]/);
  assert.match(themesCss, /html\[data-theme="light"\]/);

  const html = readFileSync(new URL('app/index.html', root), 'utf8');
  assert.match(html, /localStorage\.getItem\('arbiter:theme'\)\|\|'garnet'/);
  assert.match(html, /id="theme-switcher"/);

  const appJs = readFileSync(new URL('app/static/js/app.js', root), 'utf8');
  assert.match(appJs, /saveAccountTheme/);
  assert.match(appJs, /clearStoredTheme\(\)/);
  assert.match(appJs, /applyTheme\(currentUser\?\.theme\|\|DEFAULT_THEME\)/);
  assert.match(appJs, /classList\.add\('is-login-gate'\)/);
  assert.match(appJs, /classList\.remove\('is-login-gate'\)/);

  const shellCss = readFileSync(new URL('app/static/styles/shell.css', root), 'utf8');
  assert.match(shellCss, /\.app-shell\.is-login-gate[\s\S]*grid-template-columns:minmax\(0,1fr\)/);
  assert.match(shellCss, /\.login-card\{/);
});

test('P0 regression: fail-closed client auth, tenant dialog label intact, no undefined sidecar form or lastPattern', () => {
  const settingsView = readFileSync(new URL('app/static/js/features/settings/view.js', root), 'utf8');
  assert.match(settingsView, /async function testIntelSidecar\(button\)\s*\{\s*const form = root\.querySelector\('#settings-form'\);/);

  const exclusionDialog = readFileSync(new URL('app/static/js/ui/exclusion-dialog.js', root), 'utf8');
  assert.doesNotMatch(exclusionDialog, /\blastPattern\b/);

  const appJs = readFileSync(new URL('app/static/js/app.js', root), 'utf8');
  assert.match(appJs, /\.icon-button\[data-close-tenant-scope\]/);
  assert.match(appJs, /Boolean\(currentUser&&currentUser\.role==='admin'\)/);
  assert.doesNotMatch(appJs, /catch\{\s*currentUser=\{username:'admin'/);
});

test('P2 & AI-removal regression: ai-triage removed cleanly, retry avoids mount recursion, policy labels valid', async () => {
  const {parseRoute} = await import('../../app/static/js/router.js');
  assert.equal(parseRoute('#/ai-triage').page, 'not-found');

  const html = readFileSync(new URL('app/index.html', root), 'utf8');
  assert.doesNotMatch(html, /#\/ai-triage/);

  const settingsView = readFileSync(new URL('app/static/js/features/settings/view.js', root), 'utf8');
  assert.doesNotMatch(settingsView, /\/api\/ai\/test|normalizeOllamaBaseUrl/);

  const realtimeView = readFileSync(new URL('app/static/js/features/realtime/view.js', root), 'utf8');
  assert.doesNotMatch(realtimeView, /retry'\)\?\.addEventListener\('click',\s*\(\)\s*=>\s*\{[^}]*mount\(ctx\)/);

  const pullView = readFileSync(new URL('app/static/js/features/pull/view.js', root), 'utf8');
  assert.doesNotMatch(pullView, /retry'\)\?\.addEventListener\('click',\s*\(\)\s*=>\s*mount\(ctx\)/);

  const statsRender = readFileSync(new URL('app/static/js/features/stats/render.js', root), 'utf8');
  assert.doesNotMatch(statsRender, /id="btn-clear-secondary-drilldown"/);

  const triageView = readFileSync(new URL('app/static/js/features/triage/view.js', root), 'utf8');
  assert.doesNotMatch(triageView, /aman dibagikan/i);

  const appJs = readFileSync(new URL('app/static/js/app.js', root), 'utf8');
  assert.match(appJs, /rtToggle\.hidden=!isAdmin/);
  assert.match(appJs, /if\(!currentRoute\)return;/);

  const {generateStatsCSV} = await import('../../app/static/js/features/stats/model.js');
  const csv = generateStatsCSV({items: [{key: '=SUM(1,1)', count: 2, percentage: 100}]});
  assert.match(csv, /"'=SUM\(1,1\)"/);
});
