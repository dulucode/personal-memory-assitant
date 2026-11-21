import { uiIcon } from './icons.js';
// stats.js · 📊 统计视图（手账风 SVG 自绘图表，零依赖）
// 数据源：GET /api/stats（总量 / 类别分布 / 每日增长 / 访问热度 / 待办状态）

import { esc, loadCategories, CATEGORY_META } from './ui.js';

const CAT_COLOR = { info: '#c2a06b', honor: '#d9a02f', project: '#ffa45e',
                    work: '#ef8a5e', skill: '#7fae8d', preference: '#f787a5', other: '#ab8f9c' };

export function initStats() {
  document.getElementById('stats-refresh')?.addEventListener('click', loadStats);
}

/** 切到统计视图时由 app.js 调用 */
export function loadStats() {
  const cards = document.getElementById('stats-cards');
  if (!cards) return;
  cards.innerHTML = '<div class="stats-loading">统计加载中…</div>';
  Promise.all([fetch('/api/stats').then(async r => {
    const data = await r.json();
    if (!r.ok) throw new Error(typeof data.detail === 'string' ? data.detail : '读取统计失败 · HTTP ' + r.status);
    return data;
  }), loadCategories()]).then(([j]) => {
    renderCards(j);
    renderGrowth(j.growth || []);
    renderCats(j.by_category || {});
    renderHot(j.top_accessed || []);
  }).catch(e => { cards.innerHTML = '<div class="stats-loading">加载失败：' + esc(e.message) + '</div>'; });
}

function renderCards(j) {
  const t = j.totals || {};
  const td = j.todos || {};
  const cards = [
    ['folder', '档案记忆', t.semantic ?? 0],
    ['clock', '对话摘要', t.episodic ?? 0],
    ['paperclip', '附件文件', t.attachments ?? 0],
    ['check', '待办完成', `${td.completed ?? 0}/${td.total ?? 0}`],
  ];
  document.getElementById('stats-cards').innerHTML = cards.map(([ico, label, val]) => `
    <div class="stat-card">
      <span class="sc-ico">${uiIcon(ico)}</span>
      <div class="sc-num">${esc(String(val))}</div>
      <div class="sc-label">${esc(label)}</div>
    </div>`).join('');
}

/** 增长曲线：累计折线 + 日期轴（数据不足时显示占位提示） */
function renderGrowth(growth) {
  const svg = document.getElementById('chart-growth');
  if (!growth.length) {
    svg.innerHTML = '<text x="450" y="130" text-anchor="middle" fill="#ab946a" font-size="18">还没有记忆数据</text>';
    return;
  }
  const W = 900, H = 260, pad = { l: 46, r: 20, t: 24, b: 40 };
  const max = Math.max(1, growth[growth.length - 1].count);
  const iw = W - pad.l - pad.r, ih = H - pad.t - pad.b;
  const x = i => pad.l + (growth.length === 1 ? iw / 2 : (i / (growth.length - 1)) * iw);
  const y = v => pad.t + ih - (v / max) * ih;
  // 手账网格
  let grid = '';
  for (let i = 0; i <= 4; i++) {
    const gy = pad.t + (ih / 4) * i;
    grid += `<line x1="${pad.l}" y1="${gy}" x2="${W - pad.r}" y2="${gy}" stroke="rgba(180,145,92,.18)" stroke-dasharray="6 6"/>`;
    grid += `<text x="${pad.l - 8}" y="${gy + 4}" text-anchor="end" font-size="11" fill="#ab946a">${Math.round(max - (max / 4) * i)}</text>`;
  }
  const pts = growth.map((g, i) => `${x(i).toFixed(1)},${y(g.count).toFixed(1)}`).join(' ');
  const area = `${pad.l},${pad.t + ih} ${pts} ${pad.l + iw},${pad.t + ih}`;
  const labels = growth.filter((_, i) => i % Math.ceil(growth.length / 6) === 0 || i === growth.length - 1)
    .map(g => `<text x="${x(growth.indexOf(g)).toFixed(1)}" y="${H - 12}" text-anchor="middle" font-size="10" fill="#ab946a">${esc(g.date.slice(5))}</text>`).join('');
  svg.innerHTML = `
    ${grid}
    <polygon points="${area}" fill="rgba(255,181,71,.14)"/>
    <polyline points="${pts}" fill="none" stroke="#FFB547" stroke-width="3" stroke-linejoin="round" stroke-linecap="round"/>
    ${growth.map((g, i) => `<circle cx="${x(i).toFixed(1)}" cy="${y(g.count).toFixed(1)}" r="4" fill="#fff" stroke="#F99A28" stroke-width="2.5"/>`).join('')}
    ${labels}`;
}

/** 类别分布：横向条形 */
function renderCats(byCat) {
  const box = document.getElementById('chart-cats');
  const entries = Object.entries(byCat).sort((a, b) => b[1] - a[1]);
  if (!entries.length) { box.innerHTML = '<div class="stats-empty">暂无数据</div>'; return; }
  const max = Math.max(...entries.map(e => e[1]));
  const ZH = { info: '个人信息', honor: '荣誉奖项', project: '项目经历', work: '工作经历',
               skill: '技能证书', preference: '偏好习惯', other: '其他' };
  box.innerHTML = entries.map(([cat, n]) => `
    <div class="cat-row">
      <span class="cat-name">${esc(CATEGORY_META[cat]?.zh || ZH[cat] || cat)}</span>
      <div class="cat-bar-track"><div class="cat-bar" style="width:${Math.max(4, (n / max) * 100).toFixed(1)}%; background:${CATEGORY_META[cat]?.color || CAT_COLOR[cat] || '#ab8f9c'}"></div></div>
      <span class="cat-n">${n}</span>
    </div>`).join('');
}

/** 访问热度 TOP8 */
function renderHot(list) {
  const box = document.getElementById('chart-hot');
  if (!list.length) { box.innerHTML = '<div class="stats-empty">暂无访问记录</div>'; return; }
  const max = Math.max(1, ...list.map(x => x.count));
  box.innerHTML = list.map(x => `
    <div class="cat-row">
      <span class="cat-name hot-name">${esc(x.title)}</span>
      <div class="cat-bar-track"><div class="cat-bar hot" style="width:${Math.max(6, (x.count / max) * 100).toFixed(1)}%"></div></div>
      <span class="cat-n">${x.count}</span>
    </div>`).join('');
}
