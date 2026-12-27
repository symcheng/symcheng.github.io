'use strict';

const root = document.documentElement;
const toggle = document.querySelector('.language-toggle');
const themeToggle = document.querySelector('.theme-toggle');
const menu = document.querySelector('.menu-toggle');
const nav = document.querySelector('.navigation');
const toolbar = document.querySelector('.toolbar');
let chinese = root.lang === 'zh-CN';
root.classList.add('enhanced');

function setMenu(open) {
  menu.setAttribute('aria-expanded', String(open));
  nav.classList.toggle('open', open);
}
menu.addEventListener('click', () => setMenu(!nav.classList.contains('open')));
document.addEventListener('keydown', event => {
  if (event.key === 'Escape' && nav.classList.contains('open')) {
    setMenu(false);
    menu.focus();
  }
});
document.addEventListener('click', event => {
  if (!menu.contains(event.target)) setMenu(false);
});

function localize() {
  const lang = chinese ? 'zh' : 'en';
  root.lang = chinese ? 'zh-CN' : 'en';
  document.querySelectorAll('[data-en]').forEach(el => {
    el.textContent = el.dataset[lang];
  });
  for (const attribute of ['aria-label', 'alt', 'content', 'placeholder', 'title']) {
    document.querySelectorAll('[data-' + attribute + '-en]').forEach(el => {
      el.setAttribute(attribute, el.getAttribute('data-' + attribute + '-' + lang));
    });
  }
  toggle.querySelector('span').textContent = chinese ? 'EN' : '中文';
  toggle.setAttribute('aria-label', chinese ? 'Switch to English' : '切换至中文');
  const dark = root.dataset.theme === 'dark';
  const label = chinese ? (dark ? '切换至浅色模式' : '切换至深色模式') :
    (dark ? 'Switch to light mode' : 'Switch to dark mode');
  themeToggle.setAttribute('aria-label', label);
  themeToggle.title = label;
}

// Keep normal navigation clean. Carry explicit overrides and offline preferences
// only between pages, leaving downloads, fragment links and external URLs alone.
function syncPreferences(updatePage = false) {
  const current = {lang: chinese ? 'zh' : 'en', theme: root.dataset.theme};
  const defaults = {lang: 'en', theme: 'dark'};
  const saved = savedPreferences();
  function set(url, link) {
    for (const [key, value] of Object.entries(current)) {
      const fallback = link ? saved[key] || defaults[key] : defaults[key];
      if (value !== fallback || (link && location.protocol === 'file:')) url.searchParams.set(key, value);
      else url.searchParams.delete(key);
    }
  }
  if (updatePage) {
    const url = new URL(location.href);
    set(url, false);
    try { history.replaceState(history.state, '', url); } catch { /* file: URLs may restrict history. */ }
  }
  for (const link of document.links) {
    if (link.getAttribute('href').startsWith('#')) continue;
    const url = new URL(link.href);
    if (url.protocol !== location.protocol || url.origin !== location.origin || !url.pathname.endsWith('.html')) continue;
    set(url, true);
    if (link.dataset.portraitTheme) url.searchParams.set('theme', link.dataset.portraitTheme);
    if (url.href !== link.href) link.href = url.href;
  }
}

function choose(lang, theme) {
  try {
    localStorage.setItem('song-cheng-lang', lang);
    localStorage.setItem('song-cheng-theme', theme);
  } catch { /* Internal links carry these choices if storage is restricted. */ }
  setAppearance(lang, theme);
  chinese = lang === 'zh';
  localize();
  syncPreferences(true);
}
toggle.addEventListener('click', () => choose(chinese ? 'en' : 'zh', root.dataset.theme));
themeToggle.addEventListener('click', () => choose(chinese ? 'zh' : 'en', root.dataset.theme === 'dark' ? 'light' : 'dark'));
window.addEventListener('pageshow', event => {
  if (!event.persisted) return;
  setMenu(false);
  restorePreferences(true);
  chinese = root.lang === 'zh-CN';
  localize();
  syncPreferences(true);
});
localize();
syncPreferences();

if (toolbar) {
  const tabs = [...toolbar.querySelectorAll('[data-filter]')];
  const search = toolbar.querySelector('input');
  const topic = toolbar.querySelector('select');
  const count = toolbar.querySelector('.result-count');
  const entries = [...document.querySelectorAll('[data-key]')].map(el => {
    const translations = [...el.querySelectorAll('[data-en]')].map(node => [node.dataset.en, node.dataset.zh].join(' '));
    const keywords = [el.textContent, el.dataset.key, ...translations].join(' ').toLowerCase();
    return { el, keywords };
  });
  const params = new URLSearchParams(location.search);
  let filter = tabs.find(tab => tab.dataset.filter === params.get('type'))?.dataset.filter || '';
  search.value = params.get('q') || '';
  if (topic) {
    topic.value = params.get('topic') || '';
    if (topic.selectedIndex < 0) topic.selectedIndex = 0;
  }
  function apply(update = true) {
    const words = search.value.trim().toLowerCase().split(/\s+/);
    let total = 0;
    for (const { el, keywords } of entries) {
      const kind = el.dataset.kind;
      const match = !filter || kind === filter;
      el.hidden = !match || (topic?.value && el.dataset.topic !== topic.value) || !words.every(w => keywords.includes(w));
      if (!el.hidden) total++;
    }
    tabs.forEach(tab => tab.setAttribute('aria-pressed', String(filter === tab.dataset.filter)));
    if (count) count.textContent = total + ' / ' + entries.length;
    toolbar.querySelector('.empty').hidden = total > 0;
    if (update) {
      const url = new URL(location.href);
      for (const [key, value] of Object.entries({type: filter, topic: topic?.value, q: search.value.trim()})) {
        if (value) url.searchParams.set(key, value);
        else url.searchParams.delete(key);
      }
      try { history.replaceState(history.state, '', url); } catch { /* file: URLs can be read-only. */ }
    }
  }
  toolbar.querySelector('.reset').addEventListener('click', () => {
    filter = search.value = '';
    if (topic) topic.selectedIndex = 0;
    apply();
    search.focus();
  });
  tabs.forEach(tab => tab.addEventListener('click', () => {
    filter = tab.dataset.filter;
    apply();
  }));
  search.addEventListener('input', () => apply());
  topic?.addEventListener('change', () => apply());
  apply(false);
  toolbar.hidden = false;
}

// Native playback and full-size image links stay available without JavaScript.
const previews = document.querySelectorAll('.play-frame video');
for (const video of previews) {
  const button = video.previousElementSibling;
  button.addEventListener('click', () => {
    button.hidden = true;
    video.focus({preventScroll: true});
    video.play().catch(() => video.focus({preventScroll: true}));
  });
  video.addEventListener('play', () => {
    for (const other of previews) if (other !== video) other.pause();
  });
}

const artView = document.querySelector('.art-view');
if (artView?.showModal) {
  const figure = artView.querySelector('figure');
  artView.querySelector('button').addEventListener('click', () => artView.close());
  artView.addEventListener('click', event => {
    if (event.target === artView) artView.close();
  });
  for (const link of document.querySelectorAll('.paper-art')) {
    link.setAttribute('aria-haspopup', 'dialog');
    link.addEventListener('click', event => {
      if (event.ctrlKey || event.metaKey || event.shiftKey || event.altKey || event.button !== 0) return;
      event.preventDefault();
      const title = link.closest('.publication').querySelector('h2, h3');
      artView.querySelector('#art-title').textContent = title.textContent;
      const image = new Image(1152, 768);
      image.alt = '';
      image.src = link.href;
      const caption = document.createElement('figcaption');
      caption.textContent = link.querySelector('img').alt;
      figure.replaceChildren(image, caption);
      artView.showModal();
    });
  }
}

const chapters = document.querySelector('.chapters');
if (chapters) {
  const video = document.querySelector('video');
  const jumps = [...chapters.querySelectorAll('button')];
  let pending = null;
  function markChapter() {
    const time = pending ?? video.currentTime;
    const active = jumps.filter(b => Number(b.dataset.seek) <= time).pop() || jumps[0];
    if (active.hasAttribute('aria-current')) return;
    chapters.querySelector('[aria-current]')?.removeAttribute('aria-current');
    active.setAttribute('aria-current', 'true');
    // Follow playback inside the list without moving the document.
    const list = active.parentElement;
    if (list.scrollHeight > list.clientHeight && !list.matches(':focus-within')) {
      const row = active.getBoundingClientRect();
      const rect = list.getBoundingClientRect();
      if (row.bottom > rect.bottom || row.top < rect.top) list.scrollTop += row.top - rect.top;
    }
  }
  function seekWhenReady() {
    if (pending !== null && video.readyState >= HTMLMediaElement.HAVE_METADATA) {
      video.currentTime = pending;
      pending = null;
    }
    markChapter();
  }
  for (const jump of jumps) {
    jump.addEventListener('click', () => {
      pending = Number(jump.dataset.seek);
      seekWhenReady();
      video.play().catch(() => video.focus());
      if (video.getBoundingClientRect().top < 66) video.scrollIntoView({block: 'center'});
    });
  }
  video.addEventListener('loadedmetadata', seekWhenReady);
  video.addEventListener('seeked', markChapter);
  video.addEventListener('timeupdate', markChapter);
  chapters.hidden = false;
  markChapter();
}
