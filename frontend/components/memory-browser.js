// memory-browser.js：记忆库视图。
//
// 两种浏览模式：
//   archive  个人档案（semantic/long）：类别 chips + 搜索 + 排序 + 卡片网格
//   episodes 对话摘要（episodic/mid）：时间倒序列表
// 卡片点击 → 详情抽屉；卡片上的编辑按钮 → 录入表单。

import { esc, toast, fmtRel, fmtSize, CATEGORY_META, CATEGORIES, SOURCE_META, fileIcon } from './ui.js';
import { renderGraph } from './memory-graph.js?v=memory1';
import { organizeMemories } from './memory-organize.js?v=memory1';

const state = {
  mode: 'archive',       // archive | episodes
  category: 'all',
  q: '',
  sort: 'created',
  items: [],
  stats: null,
  focus: '',
};
let requestId = 0;

export function initLibrary() {
  document.getElementById('lib-add')?.addEventListener('click', () => {
    window.openEntryForm?.();
  });

  document.getElementById('lib-mode-archive')?.addEventListener('click', () => setMode('archive'));
  document.getElementById('lib-mode-episodes')?.addEventListener('click', () => setMode('episodes'));
  document.getElementById('lib-mode-graph')?.addEventListener('click', () => { state.focus=''; setMode('graph'); });
  document.getElementById('lib-organize')?.addEventListener('click', async () => {
    try {
      const params=new URLSearchParams({q:state.q, sort:state.sort});
      if(state.category!=='all')params.set('category',state.category);
      const r=await fetch('/api/memory/entries?'+params);
      if(!r.ok)throw new Error('读取记忆失败');
      organizeMemories(await r.json());
    } catch(e) { toast(e.message,'err'); }
  });
  window.openMemoryGraph=(focus='')=>{
    state.focus=focus; state.category='all'; state.q='';
    document.getElementById('lib-search').value=''; renderCats();
    window.switchView?.('library'); setMode('graph');
  };

  document.getElementById('lib-search')?.addEventListener('input', (e) => {
    state.q = e.target.value.trim();
    state.focus='';
    loadItems();
  });
  document.getElementById('lib-sort')?.addEventListener('change', (e) => {
    state.sort = e.target.value;
    loadItems();
  });

  // 初始拉一次统计（顶 badge / 类别 chips 数量）
  refreshStats();
}

function setMode(mode) {
  state.mode = mode;
  document.getElementById('lib-mode-archive')?.classList.toggle('active', mode === 'archive');
  document.getElementById('lib-mode-episodes')?.classList.toggle('active', mode === 'episodes');
  document.getElementById('lib-mode-graph')?.classList.toggle('active', mode === 'graph');
  document.getElementById('lib-organize').hidden=mode==='episodes';
  document.querySelector('.library-toolbar')?.style.setProperty('display', mode !== 'episodes' ? '' : 'none');
  loadItems();
}

/** 供外部（切视图 / 新增记忆后）刷新列表 */
export async function refreshLibrary() {
  await refreshStats();
  await loadItems();
}

export async function refreshStats() {
  try {
    const s = await fetch('/api/memory/stats').then(r => r.json());
    state.stats = s;
    const badge = document.getElementById('lib-total');
    if (badge) badge.textContent = String(s.archive_total ?? 0);
    renderCats();
  } catch (e) {
    console.warn('[lib stats]', e);
  }
}

async function loadItems() {
  const request=++requestId;
  const body = document.getElementById('lib-body');
  if (!body) return;
  body.innerHTML = '<div class="lib-loading">加载中…</div>';
  try {
    if(state.mode==='graph') {
      const p=new URLSearchParams({focus:state.focus,limit:'80'});
      if(state.category!=='all')p.set('category',state.category);
      if(state.q)p.set('q',state.q);
      const r=await fetch('/api/memory/graph?'+p); const graph=await r.json();
      if(request!==requestId)return;
      if(!r.ok)throw new Error(graph.detail||'图谱加载失败');
      renderGraph(body,graph,focus=>{state.focus=focus;loadItems();}); return;
    }
    let items;
    if (state.mode === 'episodes') {
      items = await fetch('/api/memory/episodes').then(r => r.json());
    } else {
      const p = new URLSearchParams();
      if (state.category !== 'all') p.set('category', state.category);
      if (state.q) p.set('q', state.q);
      p.set('sort', state.sort);
      items = await fetch('/api/memory/entries?' + p.toString()).then(r => r.json());
    }
    if(request!==requestId)return;
    state.items=items;
    renderItems();
  } catch (e) {
    if(request!==requestId)return;
    console.error('[lib load]', e);
    body.innerHTML = '<div class="lib-loading err">加载失败：' + esc(e.message) + '</div>';
  }
}

/* ---------- 类别 chips ---------- */

function renderCats() {
  const box = document.getElementById('lib-cats');
  if (!box) return;
  const by = (state.stats?.by_category) || {};
  const total = state.stats?.archive_total ?? 0;

  const chip = (key, label, count, color) => `
    <button type="button" class="lib-cat${state.category === key ? ' active' : ''}"
            data-cat="${key}" style="--tc:${color}">
      <span class="lc-dot"></span>${label}<i>${count}</i>
    </button>`;

  let html = chip('all', '全部', total, '#ef6088');
  for (const c of CATEGORIES) {
    const m = CATEGORY_META[c];
    html += chip(c, m.zh, by[c] || 0, m.color);
  }
  box.innerHTML = html;

  box.querySelectorAll('.lib-cat').forEach(btn => {
    btn.addEventListener('click', () => {
      state.category = btn.dataset.cat;
      state.focus='';
      box.querySelectorAll('.lib-cat').forEach(b => b.classList.toggle('active', b === btn));
      loadItems();
    });
  });
}

/* ---------- 条目渲染 ---------- */

function renderItems() {
  const body = document.getElementById('lib-body');
  if (!body) return;

  if (!state.items.length) {
    const empty = state.mode === 'episodes'
      ? { ico: '🕒', t: '还没有对话摘要', s: '和助手聊天后，满一段对话会自动生成摘要' }
      : { ico: '🗂', t: '记忆库还是空的', s: '点右上角「＋ 添加记忆」手动录入，\n或到「导入」页批量导入资料' };
    body.innerHTML = `
      <div class="lib-empty">
        <span class="big">${empty.ico}</span><b>${empty.t}</b>
        <span>${empty.s.replace('\n', '<br>')}</span>
      </div>`;
    return;
  }

  body.innerHTML = state.mode === 'episodes'
    ? '<div class="episode-list">' + state.items.map(renderEpisodeRow).join('') + '</div>'
    : '<div class="mem-grid">' + state.items.map(renderCard).join('') + '</div>';

  body.querySelectorAll('[data-id]').forEach(card => {
    card.addEventListener('click', (e) => {
      if (e.target.closest('button')) return; // 编辑/删除按钮自己处理
      const item = state.items.find(x => x.id === card.dataset.id);
      if (item) window.openMemoryDrawer?.(item);
    });
  });
  body.querySelectorAll('[data-act="edit"]').forEach(btn => {
    btn.addEventListener('click', (e) => {
      e.stopPropagation();
      const item = state.items.find(x => x.id === btn.closest('[data-id]')?.dataset.id);
      if (item) window.openEntryForm?.(item);
    });
  });
}

function renderCard(it) {
  const cat = CATEGORY_META[it.category] || CATEGORY_META.other;
  const title = it.metadata?.title || (it.text || '').slice(0, 24);
  const src = SOURCE_META[it.metadata?.source] || SOURCE_META.manual;
  const tags = (it.tags || []).map(t => `<span class="mc-tag">${esc(t)}</span>`).join('');
  const atts = it.attachments || [];
  return `
    <article class="mem-card" data-id="${esc(it.id)}" style="--tc:${cat.color}">
      <header class="mc-head">
        <span class="mc-cat"><span class="mc-ico">${cat.icon}</span>${cat.zh}</span>
        <span class="mc-src" title="来源：${src.zh}">${src.icon}</span>
      </header>
      <h3 class="mc-title">${esc(title)}</h3>
      ${it.metadata?.auto_semantic ? '<span class="memory-origin">自主记忆 · '+(it.metadata.confidence==null?'置信度未标注':Math.round(it.metadata.confidence*100)+'% 来源支持度')+'</span>' : ''}
      ${it.metadata?.conflicts?.some(c=>c.status==='pending') ? '<span class="memory-conflict">有待核对的说法</span>' : ''}
      <p class="mc-text">${esc(it.text || '')}</p>
      <footer class="mc-foot">
        <div class="mc-meta">
          ${it.event_time ? `<span class="mc-time" title="发生时间">📅 ${esc(it.event_time)}</span>` : ''}
          ${atts.length ? `<span class="mc-att" title="${esc(atts.map(a => a.filename).join('、'))}">${atts.slice(0, 3).map(a => fileIcon(a.filename, a.mime)).join('')}${atts.length > 3 ? '…' : ''} ${atts.length}</span>` : ''}
          <span class="mc-ago" title="录入于 ${new Date(it.created_at).toLocaleString()}">${fmtRel(it.created_at)}</span>
        </div>
        <div class="mc-tags">${tags}</div>
      </footer>
      <button type="button" class="mc-edit" data-act="edit" title="编辑">✏️</button>
    </article>
  `;
}

function renderEpisodeRow(it) {
  return `
    <article class="episode-row" data-id="${esc(it.id)}" style="--tc:#ff9e6b">
      <span class="er-ico">🕒</span>
      <div class="er-body">
        <div class="er-summary">${esc(it.summary || '(无摘要)')}</div>
        <div class="er-text">${esc((it.text || '').slice(0, 120))}${(it.text || '').length > 120 ? '…' : ''}</div>
      </div>
      <span class="er-ago">${fmtRel(it.created_at)}</span>
    </article>
  `;
}
