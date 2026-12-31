import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';

const modelUrl = new URL('../../app/static/js/features/about/model.js', import.meta.url);
const viewUrl = new URL('../../app/static/js/features/about/view.js', import.meta.url);
const routerUrl = new URL('../../app/static/js/router.js', import.meta.url);

test('about model exposes 14 valid routes across 5 sidebar groups with admin gating', async () => {
  const { ABOUT_FEATURES, ABOUT_GROUPS, filterFeatures } = await import(modelUrl);
  const { parseRoute } = await import(routerUrl);

  assert.equal(ABOUT_FEATURES.length, 14);
  assert.deepEqual(ABOUT_GROUPS, ['Semua', 'Investigasi', 'Analitik', 'Telemetri', 'Referensi', 'Sistem']);

  const groups = new Set(ABOUT_FEATURES.map(item => item.group));
  assert.equal(groups.size, 5);

  for (const item of ABOUT_FEATURES) {
    assert.equal(parseRoute(`#/${item.page}`).page, item.page, `route ${item.page} must resolve`);
  }

  const adminPages = ABOUT_FEATURES.filter(item => item.admin === true).map(item => item.page).sort();
  assert.deepEqual(adminPages, ['database', 'settings']);

  assert.equal(filterFeatures(ABOUT_FEATURES).length, 14);
  assert.equal(filterFeatures(ABOUT_FEATURES, { group: 'Investigasi' }).length, 3);
  assert.equal(filterFeatures(ABOUT_FEATURES, { group: 'Sistem' }).length, 2);
  assert.equal(filterFeatures(ABOUT_FEATURES, { query: 'wazuh' }).length, 2);
  assert.equal(filterFeatures(ABOUT_FEATURES, { query: 'shift+click' }).length, 1);
  assert.equal(filterFeatures(ABOUT_FEATURES, { group: 'Referensi', query: 'error-codes' }).length, 1);
  assert.equal(filterFeatures(ABOUT_FEATURES, { group: 'Sistem', query: 'triage' }).length, 0);
  assert.equal(filterFeatures(ABOUT_FEATURES, { query: 'no-such-destination-xyz' }).length, 0);
});

test('about module honors forensic wording rules and zero-CDN policy', () => {
  const modelSrc = readFileSync(modelUrl, 'utf8');
  const viewSrc = readFileSync(viewUrl, 'utf8');
  const combined = `${modelSrc}\n${viewSrc}`;

  assert.doesNotMatch(combined, /\b(clean|aman|safe)\b/i);
  assert.match(combined, /Belum ada cache/);
  assert.match(combined, /Tidak ada deteksi/);
  assert.match(combined, /Versi tersamarkan—tinjau sebelum dibagikan/);
  assert.doesNotMatch(combined, /https:\/\/cdn|fonts\.googleapis|tailwindcss|onclick=/i);
});
