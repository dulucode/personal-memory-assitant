// status-bar.js：顶栏状态胶囊（LLM / Embedding / SSE）+ 大屏时钟。
// 5 秒轮询 /api/settings；绿（已配）/ 橙（缺 key）/ 红（离线）。

import { esc, fmtClock } from './ui.js';

export function initStatusBar() {
  refresh();
  setInterval(refresh, 5000);
}

export function initClock() {
  const time = document.getElementById('clock-time');
  const date = document.getElementById('clock-date');
  const week = ['周日', '周一', '周二', '周三', '周四', '周五', '周六'];
  function tick() {
    const d = new Date();
    if (time) time.textContent = fmtClock(d);
    if (date) date.textContent = `${d.getFullYear()}年${d.getMonth() + 1}月${d.getDate()}日 · ${week[d.getDay()]}`;
    tickAnalog(d);
  }
  tick();
  setInterval(tick, 1000);
}

/** 模拟钟表：时分秒指针随真实时间转动 */
function tickAnalog(d) {
  const h = document.getElementById('ac-hour');
  const m = document.getElementById('ac-minute');
  const sec = document.getElementById('ac-second');
  if (!h || !m || !sec) return;
  const ms = d.getMilliseconds() / 1000;
  const s = d.getSeconds() + ms;
  const mi = d.getMinutes() + s / 60;
  const hr = (d.getHours() % 12) + mi / 60;
  h.style.transform = `rotate(${hr * 30}deg)`;
  m.style.transform = `rotate(${mi * 6}deg)`;
  sec.style.transform = `rotate(${s * 6}deg)`;
}

async function refresh() {
  const bar = document.getElementById('status-bar');
  if (!bar) return;
  try {
    const s = await fetch('/api/settings').then(r => r.json());
    bar.innerHTML = renderPills(s);
  } catch (e) {
    bar.innerHTML = '<span class="status-pill err"><span class="dot pulse"></span>API 离线</span>';
  }
}

function renderPills(s) {
  const llm = s.llm || {};
  const emb = s.embedding || {};

  const llmPill = llm.api_key
    ? `<span class="status-pill ok" title="LLM · ${esc(llm.model || 'ready')}">
        <span class="dot pulse"></span><span class="status-full">LLM · ${esc(llm.model || 'ready')}</span><span class="status-short">LLM 在线</span>
      </span>`
    : `<span class="status-pill warn" title="请在设置中配置 LLM">
        <span class="dot pulse"></span>LLM 未配置
      </span>`;

  const embPill = emb.api_key
    ? `<span class="status-pill ok" title="${esc(emb.model || 'Embedding')}"><span class="dot"></span><span class="status-full">${esc(emb.model || 'Embedding')}</span><span class="status-short">向量模型在线</span></span>`
    : `<span class="status-pill warn" title="未配置嵌入模型，使用本地关键词检索"><span class="dot"></span><span class="status-full">本地关键词检索</span><span class="status-short">关键词检索</span></span>`;

  return llmPill + embPill + `<span class="status-pill ok"><span class="dot pulse"></span>SSE LIVE</span>`;
}
