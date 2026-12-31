import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync, readdirSync, statSync } from 'node:fs';
import { join } from 'node:path';

const root = new URL('../../app/', import.meta.url);

function walkJs(dir) {
  const out = [];
  for (const entry of readdirSync(dir)) {
    const full = join(dir, entry);
    if (statSync(full).isDirectory()) out.push(...walkJs(full));
    else if (full.endsWith('.js')) out.push(full);
  }
  return out;
}

test('semantic badge classes, chart tokens, and centered document layouts exist', () => {
  const components = readFileSync(new URL('static/styles/components.css', root), 'utf8');
  const tokens = readFileSync(new URL('static/styles/tokens.css', root), 'utf8');
  const themes = readFileSync(new URL('static/styles/themes.css', root), 'utf8');
  const indexHtml = readFileSync(new URL('index.html', root), 'utf8');

  for (const name of ['critical', 'high', 'danger', 'medium', 'warning', 'low', 'neutral', 'success', 'info', 'primary']) {
    assert.match(components, new RegExp(`\\.badge\\.${name}\\b`), `missing .badge.${name} in components.css`);
  }
  for (let i = 1; i <= 8; i += 1) {
    assert.match(tokens, new RegExp(`--chart-${i}:`), `missing --chart-${i} in tokens.css`);
  }
  assert.match(components, /\.about-page\{[^}]*margin-inline:\s*auto/);
  assert.match(components, /\.search-field,\s*\.search-input-wrap\s*\{\s*position:relative;/);
  assert.doesNotMatch(components, /AI Triage page/);
  assert.doesNotMatch(themes, /inset 3px 0 0 #B8283F/);
  assert.match(indexHtml, /<meta name="color-scheme" content="dark">/);
  assert.match(indexHtml, /aria-labelledby="workspace-tenant-label workspace-tenant"/);
  assert.match(indexHtml, /id="tenant-scope-dialog"[^>]*closedby="any"/);
});

test('JS views contain zero deprecated undefined CSS custom properties', () => {
  const jsRoot = new URL('static/js/', root).pathname;
  const forbidden = ['--border-subtle', '--radius-sm', '--bg-surface', '--font-mono', '--danger'];
  for (const file of walkJs(jsRoot)) {
    const src = readFileSync(file, 'utf8');
    for (const token of forbidden) {
      assert.ok(!src.includes(token), `${file} references undefined token ${token}`);
    }
  }
});
