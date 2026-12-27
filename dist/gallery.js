'use strict';

(() => {
  const filters = document.querySelector('.gallery-filters');
  const tabs = [...filters.querySelectorAll('button')];
  const items = [...document.querySelectorAll('.gallery-item')];
  const viewer = document.querySelector('.gallery-view');
  let selection = items;

  function select(group) {
    selection = items.filter(item => {
      item.hidden = group !== 'all' && item.dataset.collection !== group;
      return !item.hidden;
    });
    tabs.forEach(tab => tab.setAttribute('aria-pressed', String(group === tab.dataset.collection)));

    const url = new URL(location.href);
    if (group === 'all') url.searchParams.delete('collection');
    else url.searchParams.set('collection', group);
    if (url.href !== location.href) {
      try { history.replaceState(history.state, '', url); } catch { /* Offline previews can restrict history. */ }
    }
  }

  const initial = new URL(location.href).searchParams.get('collection');
  select(tabs.some(tab => tab.dataset.collection === initial) ? initial : 'all');
  for (const tab of tabs) {
    tab.addEventListener('click', () => select(tab.dataset.collection));
  }
  filters.hidden = false;

  if (!viewer?.showModal) return;
  const plate = viewer.querySelector('figure');
  let current = 0;
  let origin;
  function show(index) {
    current = (index + selection.length) % selection.length;
    const item = selection[current];
    const image = new Image();
    image.src = item.querySelector('.gallery-art').href;
    image.alt = '';
    const caption = item.querySelector('figcaption').cloneNode(true);
    caption.querySelector('h2').id = 'gallery-title';
    caption.querySelector('p').id = 'gallery-note';
    const onSource = plate.contains(document.activeElement);
    plate.replaceChildren(image, caption);
    if (onSource) caption.querySelector('a').focus({ preventScroll: true });
  }

  for (const item of items) {
    const link = item.querySelector('.gallery-art');
    link.setAttribute('aria-haspopup', 'dialog');
    link.addEventListener('click', event => {
      if (event.button || event.altKey || event.ctrlKey || event.metaKey || event.shiftKey) return;
      event.preventDefault();
      origin = link;
      show(selection.indexOf(item));
      viewer.showModal();
    });
  }

  viewer.querySelector('.gallery-close').addEventListener('click', () => viewer.close());
  viewer.querySelector('.gallery-next').addEventListener('click', () => show(current + 1));
  viewer.querySelector('.gallery-prev').addEventListener('click', () => show(current - 1));
  viewer.addEventListener('keydown', event => {
    if (event.altKey || event.ctrlKey || event.metaKey || event.shiftKey) return;
    if (event.key === 'ArrowRight' || event.key === 'ArrowLeft') {
      event.preventDefault();
      show(current + (event.key === 'ArrowRight' ? 1 : -1));
    }
  });
  viewer.addEventListener('click', event => {
    if (event.target === viewer) viewer.close();
  });
  viewer.addEventListener('close', () => {
    plate.replaceChildren();
    origin.focus({ preventScroll: true });
  });

  // A single horizontal swipe changes paintings. Leave pinch zoom and vertical scrolling alone.
  let start;
  plate.addEventListener('touchstart', event => {
    start = event.touches.length === 1 ? event.touches[0] : null;
  }, { passive: true });
  plate.addEventListener('touchend', event => {
    if (!start) return;
    const dx = event.changedTouches[0].clientX - start.clientX;
    const dy = event.changedTouches[0].clientY - start.clientY;
    start = null;
    if (Math.abs(dx) > 45 && Math.abs(dx) > 1.5 * Math.abs(dy)) show(current + (dx < 0 ? 1 : -1));
  });
})();
