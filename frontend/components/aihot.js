// AIHOT news view. All external text is treated as untrusted content.
import { esc } from './ui.js';

let allItems = [];
let activeCat = '全部';
let requestId = 0;

export function initAihot() {
  document.getElementById('ah-refresh')?.addEventListener('click', () => load(true));
  document.querySelectorAll('#ah-window button').forEach(btn => {
    btn.addEventListener('click', () => {
      document.querySelectorAll('#ah-window button').forEach(b => b.classList.toggle('active', b === btn));
      load();
    });
  });
}

export function loadAihot() { load(); }

function endpoint() {
  const mode = document.querySelector('#ah-window button.active')?.dataset.w || '24h';
  if (mode === 'hot' || mode === 'daily') return `/api/aihot/${mode}`;
  return `/api/aihot/latest?window=${mode === '7d' ? '7d' : '24h'}`;
}

async function load(force = false) {
  const list = document.getElementById('ah-list');
  if (!list) return;
  const thisRequest = ++requestId;
  list.innerHTML = '<div class="ah-loading">正在查询 AIHOT…</div>';
  try {
    const url = endpoint() + (force ? (endpoint().includes('?') ? '&' : '?') + 'force=true' : '');
    const response = await fetch(url);
    const data = await response.json();
    if (!response.ok) throw new Error(data.detail || `HTTP ${response.status}`);
    if (thisRequest !== requestId) return;
    allItems = Array.isArray(data.items) ? data.items : [];
    activeCat = '全部';
    renderCats();
    renderItems();
    document.getElementById('ah-count').textContent = String(allItems.length);
    document.getElementById('ah-updated').textContent = data.title || '';
  } catch (error) {
    if (thisRequest !== requestId) return;
    list.innerHTML = `<div class="ah-loading">加载失败：${esc(error.message)}<br>可稍后刷新重试，或访问 <a href="https://aihot.news" target="_blank" rel="noopener noreferrer">AIHOT</a>。</div>`;
  }
}

function renderCats() {
  const box = document.getElementById('ah-cats');
  const cats = ['全部', ...new Set(allItems.map(item => item.category).filter(Boolean))];
  box.innerHTML = cats.map(cat => `<button type="button" class="ah-cat${cat === activeCat ? ' active' : ''}">${esc(cat)}</button>`).join('');
  box.querySelectorAll('.ah-cat').forEach(btn => btn.addEventListener('click', () => {
    activeCat = btn.textContent;
    renderCats();
    renderItems();
  }));
}

function safeUrl(value, aihotOnly = false) {
  try {
    const url = new URL(value);
    if (url.protocol !== 'https:' || url.username || url.password) return '';
    if (aihotOnly && url.hostname !== 'aihot.news') return '';
    return esc(url.href);
  } catch { return ''; }
}

function renderItems() {
  const list = document.getElementById('ah-list');
  const items = allItems.filter(item => activeCat === '全部' || item.category === activeCat);
  if (!items.length) {
    list.innerHTML = '<div class="ah-loading">该范围暂无 AIHOT 条目。</div>';
    return;
  }
  list.innerHTML = items.map(item => {
    const page = safeUrl(item.url, true);
    const original = safeUrl(item.original);
    const story = safeUrl(item.story);
    if (!page) return '';
    return `<article class="ah-card">
      <header class="ah-card-head">
        <a class="ah-title" href="${page}" target="_blank" rel="noopener noreferrer">${esc(item.title)}</a>
        <span class="ah-meta">${esc([item.source, item.time, item.category].filter(Boolean).join(' · '))}</span>
      </header>
      ${item.summary ? `<p class="ah-summary">${esc(item.summary)}</p>` : ''}
      ${item.reason ? `<p class="ah-reason">推荐理由：${esc(item.reason)}</p>` : ''}
      <footer class="ah-card-foot">
        <a class="ah-link" href="${page}" target="_blank" rel="noopener noreferrer">AIHOT 阅读页 ↗</a>
        ${original ? `<a class="ah-link" href="${original}" target="_blank" rel="noopener noreferrer">原文 ↗</a>` : ''}
        ${story ? `<a class="ah-link" href="${story}" target="_blank" rel="noopener noreferrer">来龙去脉 ↗</a>` : ''}
      </footer>
    </article>`;
  }).join('');
}
