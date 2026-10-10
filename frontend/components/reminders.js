// reminders.js · 待办到期提醒（页内横幅 + 浏览器通知双通道）
// 打开应用时检查 /api/todos/reminders：有到期/逾期则显示顶部横幅 + 系统通知（授权一次）。
// 每天最多打扰一次（localStorage 记录当日已提醒）。

const DISMISS_KEY = 'pm-reminder-dismissed';

function today() { return new Date().toISOString().slice(0, 10); }

function alreadyDismissedToday(payload) {
  try { return window.pmStorage.getItem(DISMISS_KEY) === today() + ':' + payload.length; }
  catch { return false; }
}

function requestNotify() {
  try {
    if ('Notification' in window && Notification.permission === 'default') {
      Notification.requestPermission();
    }
  } catch { /* 忽略 */ }
}

function notifySystem(overdue, dueToday) {
  try {
    if (!('Notification' in window) || Notification.permission !== 'granted') return;
    const parts = [];
    if (overdue.length) parts.push(`${overdue.length} 条已逾期`);
    if (dueToday.length) parts.push(`${dueToday.length} 条今天到期`);
    const first = (overdue[0] || dueToday[0])?.title || '';
    new Notification('个人记忆助手 · 待办提醒', {
      body: `你有${parts.join('、')}。最近一条：${first}`,
      tag: 'pm-todo-reminder-' + today(),
    });
  } catch { /* 忽略 */ }
}

function updateBadge(overdue, dueToday) {
  const n = overdue.length + dueToday.length;
  const tab = document.querySelector('#view-tabs .side-item[data-view="todos"]');
  if (!tab) return;
  let badge = tab.querySelector('.todo-badge');
  if (!n) { badge?.remove(); return; }
  if (!badge) {
    badge = document.createElement('span');
    badge.className = 'todo-badge';
    tab.appendChild(badge);
  }
  badge.textContent = String(n);
}

function showBanner(container, overdue, dueToday) {
  const old = document.getElementById('todo-reminder-banner');
  if (old) old.remove();
  const items = [...overdue, ...dueToday].slice(0, 4);
  const banner = document.createElement('div');
  banner.id = 'todo-reminder-banner';
  banner.innerHTML = `
    <span class="trb-ico">⏰</span>
    <span class="trb-text">
      <b>待办提醒：</b>
      ${overdue.length ? `<b class="trb-overdue">${overdue.length} 条已逾期</b>` : ''}
      ${dueToday.length ? `<b>${dueToday.length} 条今天到期</b>` : ''}
      <span class="trb-first">最近：${(items[0]?.title || '').slice(0, 24)}</span>
    </span>
    <button type="button" class="trb-btn">去处理</button>
    <button type="button" class="trb-close" title="今日不再提醒">×</button>
  `;
  banner.querySelector('.trb-btn').addEventListener('click', () => {
    window.gotoLibrary?.('todos');
    banner.remove();
  });
  banner.querySelector('.trb-close').addEventListener('click', () => {
    try { window.pmStorage.setItem(DISMISS_KEY, today() + ':' + (overdue.length + dueToday.length)); } catch {}
    banner.remove();
  });
  container.prepend(banner);
}

export function initReminders() {
  const host = document.querySelector('.app-main') || document.body;
  const check = async () => {
    try {
      const r = await fetch('/api/todos/reminders');
      if (!r.ok) return;
      const j = await r.json();
      const overdue = j.overdue || [];
      const dueToday = j.due_today || [];
      if (!overdue.length && !dueToday.length) { updateBadge([], []); return; }
      if (alreadyDismissedToday([...overdue, ...dueToday])) return;
      showBanner(host, overdue, dueToday);
      updateBadge(overdue, dueToday);
      requestNotify();
      notifySystem(overdue, dueToday);
    } catch { /* 静默 */ }
  };
  setTimeout(check, 1800);
  // 每 30 分钟复查一次（应用长开场景）
  setInterval(check, 30 * 60 * 1000);
}
