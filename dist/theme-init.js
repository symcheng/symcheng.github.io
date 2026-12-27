// Read preferences before the first paint. A shared link can override this visit.
'use strict';

function savedPreferences() {
  const saved = {};
  try {
    saved.lang = localStorage.getItem('song-cheng-lang');
    saved.theme = localStorage.getItem('song-cheng-theme');
  } catch { /* Some private and file: previews disallow storage. */ }
  return saved;
}

function setAppearance(lang, theme) {
  document.documentElement.lang = lang === 'zh' ? 'zh-CN' : 'en';
  document.documentElement.dataset.theme = theme;
  document.documentElement.style.colorScheme = theme;
  document.querySelector('meta[name="theme-color"]').content = theme === 'dark' ? '#101f2c' : '#fcf8ef';
}

function restorePreferences(back) {
  const requested = new URLSearchParams(location.search);
  const saved = savedPreferences();
  function choice(key, options) {
    const values = [requested.get(key), saved[key]];
    if (back) values.reverse();
    return values.find(value => options.includes(value)) || options[0];
  }
  setAppearance(choice('lang', ['en', 'zh']), choice('theme', ['dark', 'light']));
}

restorePreferences(performance.getEntriesByType('navigation')[0]?.type === 'back_forward');
