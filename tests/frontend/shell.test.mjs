import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync, existsSync} from 'node:fs';
const root = new URL('../../', import.meta.url);
test('application loads local modular shell with six real destinations and no CDN dependency', () => {
  const html = readFileSync(new URL('app/index.html', root), 'utf8');
  assert.match(html, /src="\/static\/js\/app.js"/);
  assert.match(html, /type="module"/);
  assert.doesNotMatch(html, /fonts.googleapis|onclick=/);
  assert.match(html, /id="main-content"/);
  assert.match(html, /aria-live="polite"/);
  assert.match(html, /data-page="flags" href="#\/flags"/);
  assert.match(html, /data-page="about" href="#\/about"/);
  assert.doesNotMatch(html, /id="help-button"|id="help-dialog"/);
  for (const file of [
    'app.js',
    'features/triage/view.js',
    'features/flags/view.js',
    'features/monitoring/view.js',
    'features/stats/view.js',
    'features/incidents/view.js',
    'features/imports/view.js',
    'features/reports/view.js',
    'features/database/view.js',
    'features/about/model.js',
    'features/about/view.js',
  ]) assert.ok(existsSync(new URL(`app/static/js/${file}`, root)), file);
});
