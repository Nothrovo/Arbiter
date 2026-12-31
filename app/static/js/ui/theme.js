/* Theme manager — applies a design-token theme to <html data-theme>,
   persists a browser fast-cache in localStorage to avoid FOUC, and
   syncs the active choice to the signed-in user's account. */

import {json} from '../api/client.js';

export const DEFAULT_THEME = 'garnet';

export const THEMES = [
  ['garnet', 'Garnet (Default)', 'linear-gradient(180deg, #FBE6E8 0%, #B8283F 50%, #330511 100%)'],
  ['dark', 'Gelap', '#111111'],
  ['light', 'Terang', '#f4f4f5'],
  ['midnight', 'Midnight Biru', '#121a2f'],
  ['ember', 'Ember Amber', '#201910'],
  ['forest', 'Hutan Hijau', '#131c15'],
  ['violet', 'Violet', '#1b1528'],
  ['contrast', 'Kontras Tinggi', '#000000'],
];

const KEY = 'arbiter:theme';

export function themeNames() {
  return THEMES.map(([key]) => key);
}

export function normalizeTheme(name) {
  const clean = typeof name === 'string' ? name.trim().toLowerCase() : '';
  return themeNames().includes(clean) ? clean : DEFAULT_THEME;
}

export function themeInfo(name) {
  const clean = normalizeTheme(name);
  return THEMES.find(([key]) => key === clean) || THEMES[0];
}

export function getTheme() {
  if (typeof document !== 'undefined') {
    const attr = document.documentElement?.getAttribute('data-theme');
    if (attr && themeNames().includes(attr)) return attr;
  }
  try {
    if (typeof localStorage !== 'undefined') {
      const stored = localStorage.getItem(KEY);
      if (stored && themeNames().includes(stored)) return stored;
    }
  } catch {
    /* localStorage unavailable (privacy mode) */
  }
  return DEFAULT_THEME;
}

export function applyTheme(name, {persist = true, emit = true} = {}) {
  const theme = normalizeTheme(name);
  if (typeof document !== 'undefined' && document.documentElement) {
    document.documentElement.setAttribute('data-theme', theme);
    const metaScheme = document.querySelector?.('meta[name="color-scheme"]');
    if (metaScheme) metaScheme.content = theme === 'light' ? 'light' : 'dark';
  }
  if (persist) {
    try {
      if (typeof localStorage !== 'undefined') localStorage.setItem(KEY, theme);
    } catch {
      /* non-fatal: theme still applies for this session */
    }
  }
  if (emit && typeof window !== 'undefined' && typeof window.dispatchEvent === 'function' && typeof CustomEvent !== 'undefined') {
    window.dispatchEvent(new CustomEvent('arbiter:theme-changed', {detail: {theme}}));
  }
  return theme;
}

export function clearStoredTheme() {
  try {
    if (typeof localStorage !== 'undefined') localStorage.removeItem(KEY);
  } catch {
    /* non-fatal */
  }
  return applyTheme(DEFAULT_THEME, {persist: false});
}

export function initTheme() {
  return applyTheme(getTheme());
}

export async function saveAccountTheme(name, requestOrOptions = json) {
  const previous = getTheme();
  const chosen = applyTheme(name);
  let requestFn = json;
  let signal;
  if (typeof requestOrOptions === 'function') {
    requestFn = requestOrOptions;
  } else if (requestOrOptions && typeof requestOrOptions === 'object') {
    if (typeof requestOrOptions.requestFn === 'function') requestFn = requestOrOptions.requestFn;
    signal = requestOrOptions.signal;
  }
  try {
    const options = {
      method: 'PUT',
      headers: {'Content-Type': 'application/json'},
      body: JSON.stringify({theme: chosen}),
    };
    if (signal) options.signal = signal;
    const res = await requestFn('/api/auth/me/theme', options);
    const synced = applyTheme(res?.theme || res?.user?.theme || chosen);
    return {theme: synced, user: res?.user || null};
  } catch (error) {
    applyTheme(previous);
    throw error;
  }
}
