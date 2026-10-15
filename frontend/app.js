// 个人记忆助手 · 主入口
// 顶栏视图：对话、记忆库、待办、统计、AI 热点、导入与设置。

import { initStatusBar, initClock } from './components/status-bar.js';
import { initEventStream } from './components/event-stream.js';
import { initChat } from './components/chat.js?v=memory1';
import { initLibrary, refreshLibrary, refreshStats } from './components/memory-browser.js?v=memory1';
import { initEntryForm } from './components/memory-form.js';
import { initDrawer } from './components/memory-detail.js?v=memory1';
import { initImporter } from './components/importer.js';
import { initSettings, loadSettingsView } from './components/settings.js?v=memory1';
import { toast } from './components/ui.js';
import { initThreeBg } from "./components/three-bg.js";
import { initTodos, refreshTodos } from './components/todos.js';
import { initReminders } from './components/reminders.js';
import { initAihot, loadAihot } from './components/aihot.js';
import { initStats, loadStats } from './components/stats.js';
import { initResumeView } from './components/resume.js?v=pm54';
import { initPptView, loadPptView } from './components/ppt.js?v=pm42';
import { initJobAgent } from './components/job-agent.js?v=pm54';
import { initInterviewAgent } from './components/interview-agent.js?v=pm54';
import { initCareer, loadCareer, openCareer } from './components/career.js?v=pm54';
import { initSkillManager, loadSkillManager } from './components/skill-manager.js?v=pm52';

import { initAccountGate, initBackupAccounts } from './components/accounts.js?v=pm42';
await initAccountGate();
document.body.classList.remove('account-locked');
initBackupAccounts();

initClock();
initStatusBar();
initEventStream();
initDrawer();
initSettings();
initChat();
initEntryForm();
initLibrary();
initImporter();
initThreeBg();
initReminders();
initAihot();
initStats();
initTodos();
initResumeView();
initPptView();
initJobAgent();
initInterviewAgent();
initCareer();
initSkillManager();

// 跨组件刷新入口（录入表单 / 导入入库后调用）
window.refreshLibrary = refreshLibrary;


/* ---------- 视图切换（侧栏导航） ---------- */
const tabsBox = document.getElementById('view-tabs');

function switchView(name, id = '') {
  let careerTarget = '';
  if (['resume','agent','interview'].includes(name)) {
    careerTarget = name; name = 'career';
  }
  document.body.dataset.view = name;
  for (const section of document.querySelectorAll('.view')) {
    section.hidden = section.id !== `view-${name}`;
  }
  const btn = tabsBox.querySelector(`.side-item[data-view="${name}"]`);
  tabsBox.querySelectorAll('.side-item').forEach(b => b.classList.toggle('active', b === btn));
  if (name === 'library') refreshLibrary();
  if (name === 'settings') loadSettingsView();
  if (name === 'stats') loadStats();
  if (name === 'aihot') loadAihot();
  if (name === 'todos') refreshTodos();
  if (name === 'ppt') loadPptView();
  if (name === 'career') {
    if (careerTarget) openCareer(careerTarget, id).catch(error=>toast(error.message,'err'));
    else loadCareer();
  }
  if (name === 'skills') loadSkillManager();
}

tabsBox.addEventListener('click', (e) => {
  const btn = e.target.closest('.side-item[data-view]');
  if (btn) switchView(btn.dataset.view);
});

switchView('chat');
window.addEventListener('open-agent-tool', async event => {
  const {view,id}=event.detail;
  if (!['resume','ppt','agent','interview','career','aihot','todos'].includes(view)) return;
  switchView(view, id);
});

/* ---------- 全局事件联动 ---------- */
// 聊天里固化了新记忆 → 刷新记忆库统计
window.addEventListener('memory-consolidated', () => document.body.dataset.view==='library'?refreshLibrary():refreshStats());
window.addEventListener('todo-changed', () => refreshTodos());
// 附件/条目变化 → 刷新（由各组件自行调用 window.refreshLibrary）

// 让「查看记忆库」之类跳转更容易
window.gotoLibrary = (mode) => {
  switchView('library');
  if (mode) {
    const btn = document.getElementById(mode === 'episodes' ? 'lib-mode-episodes' : 'lib-mode-archive');
    btn?.click();
  }
};
window.switchView=switchView;
