import { esc, toast } from './ui.js';

const $ = id => document.getElementById(id);
const states = {running:'面试官正在思考', waiting_input:'等待你的回答', waiting_review:'请先查看本题反馈', completed:'面试已完成', failed:'执行失败', interrupted:'进度已保存', paused:'已暂停', cancelled:'已取消'};
const levels = {basic:'基础', intermediate:'进阶', advanced:'深入'};
const ratings = {good:'较好', partial:'部分达到', needs_work:'需要练习'};
let selected = null, timer = null, busy = false, sequence = 0, current = null;
let ready = false;
const upgradeMessage = '当前后台尚未加载新版模拟面试功能，请重启本地后台后刷新页面；无需重新配置模型。';

async function checkBackend() {
  ready = false;
  $('interview-start').disabled = true;
  const notice = $('interview-backend-notice');
  try {
    const response = await fetch('/api/interview-agent/capabilities');
    if (response.status === 404) throw new Error(upgradeMessage);
    if (!response.ok) throw new Error('无法检查面试后台，请确认服务正常运行后点击重新检查。');
    const data = await response.json();
    if (data.version < 2 || !data.review_gate) throw new Error(upgradeMessage);
    ready = true; notice.hidden = true;
  } catch (error) {
    $('interview-backend-message').textContent = error.message;
    notice.hidden = false;
  }
  $('interview-start').disabled = !ready || busy;
  $('interview-detail').querySelectorAll('button').forEach(b => b.disabled = !ready || busy);
  return ready;
}

async function api(path, body) {
  const response = await fetch('/api/interview-agent' + path, body === undefined ? {} : {
    method:'POST', headers:{'content-type':'application/json'}, body:JSON.stringify(body),
  });
  const value = await response.json();
  if (response.status === 404 && value.detail === 'Not Found') throw new Error(upgradeMessage);
  if (!response.ok) throw new Error(typeof value.detail === 'string' ? value.detail : '请求失败，请检查输入');
  return value;
}

function reviewHtml(r) {
  return `<div class="interview-review"><p class="agent-caption">模型反馈 · 回答引文已核对，技术判断仍需验证</p>
    <div class="agent-actions">${[['表达',r.clarity],['技术',r.correctness],['深度',r.depth]].map(([name,value]) => `<span class="agent-badge">${name}：${esc(ratings[value])}</span>`).join('')}</div>
    ${r.findings.map(f => `<blockquote>${esc(f.quote)}</blockquote><p>${esc(f.comment)}</p>`).join('')}
    <h4>改进建议</h4><p>${esc(r.improvement)}</p>
    <details><summary>示范答题思路（请结合实际经历调整）</summary><p>${esc(r.reference_answer)}</p></details></div>`;
}

function render(task) {
  current = task;
  const last = task.turns.at(-1);
  const waiting = task.status === 'waiting_input' && last && !last.answer;
  const recoverable = ['failed','interrupted','paused'].includes(task.status);
  const reviewing = task.status === 'waiting_review' && last?.review;
  const canFinish = (waiting || recoverable || reviewing) && task.turns.some(t => t.answer);
  $('interview-detail').innerHTML = `<div class="agent-task-heading"><div><span class="agent-eyebrow">模拟面试</span><h2>${esc(task.input.title)}</h2><p>${esc(states[task.status] || task.status)} · 已反馈 ${task.turns.filter(t => t.review).length} / ${Number(task.input.rounds)} 题</p></div>
    <div class="agent-actions"><a class="sb-btn" href="/api/interview-agent/tasks/${encodeURIComponent(task.id)}/download" download>下载面试记录</a>${!['completed','cancelled'].includes(task.status) ? '<button class="sb-btn" data-interview-action="cancel">取消面试</button>' : ''}</div></div>
    ${task.error ? `<p class="agent-notice" role="status">${esc(task.error)}</p>` : ''}
    ${recoverable ? '<button class="sb-btn primary" data-interview-action="continue">恢复面试</button>' : ''}
    ${waiting ? `<form id="interview-answer-form" class="agent-answer"><span class="agent-badge">第 ${Number(last.number)} 题 · ${esc(levels[last.difficulty])} · ${esc(last.topic)}</span><h3>${esc(last.question)}</h3>
      <label>你的回答<textarea name="answer" rows="7" minlength="2" maxlength="6000" required placeholder="可以描述思路、技术决策和验证过程；不会时也可以直接说明。"></textarea></label>
      <button class="sb-btn primary" type="submit">提交回答，查看反馈</button><small>回答保存在本次面试；会发送给你配置的模型，不会自动写入个人记忆。</small></form>` : ''}
    ${reviewing ? `<section class="agent-match" id="interview-current-review"><h3>第 ${Number(last.number)} 题反馈</h3><p>${esc(last.question)}</p>${reviewHtml(last.review)}<p class="agent-caption">看完后选择继续；针对本题追问也占用一题。</p><div class="agent-actions"><button class="sb-btn primary" data-interview-action="next">${task.turns.length >= task.input.rounds ? '查看面试总结' : '继续下一题'}</button>${task.turns.length < task.input.rounds ? '<button class="sb-btn" data-interview-action="follow_up">针对本题追问</button>' : ''}</div></section>` : ''}
    ${task.status === 'running' ? '<p class="agent-notice" role="status">正在处理，已提交的回答已保存；反馈完成后由你选择是否继续。</p>' : ''}
    ${canFinish && !(reviewing && task.turns.length >= task.input.rounds) ? '<button class="sb-btn" data-interview-action="finish">提前结束并生成反馈</button>' : ''}
    ${task.report ? `<section class="agent-match"><h3>面试反馈与练习计划</h3><p>共完成 ${Number(task.report.reviewed_rounds)} 题${task.report.early_end ? '，本次提前结束' : ''}。下方反馈基于每轮回答；评价是模型建议。</p>
      <div class="agent-plan">${task.report.practice.map(p => `<article><span>来自第 ${Number(p.round)} 题</span><strong>${esc(p.title)}</strong><p>${esc(p.notes)}</p></article>`).join('')}</div>
      <div class="agent-save"><button class="sb-btn primary" data-interview-action="todos">${task.todo_ids.length ? '练习已保存 · 再次核对' : '将练习加入待办'}</button></div></section>` : ''}
    <h3>问题与回答记录</h3>${task.turns.filter(t => t.answer).map(t => `<article class="agent-match"><h4>第 ${Number(t.number)} 题 · ${esc(t.question)}</h4><p class="interview-answer-text">${esc(t.answer)}</p>${t.review ? reviewing && t === last ? '<p class="agent-caption">本题反馈见上方。</p>' : reviewHtml(t.review) : '<p class="agent-caption">回答已保存，反馈待生成</p>'}</article>`).join('') || '<p class="agent-caption">提交回答后，在这里查看每轮反馈。</p>'}
    <details class="agent-events"><summary>执行记录</summary><ol>${task.events.slice(-20).map(e => `<li><div>${esc(e.message)}${e.reason ? `<small>${esc(e.reason)}</small>` : ''}</div></li>`).join('')}</ol></details>
    <details class="agent-sources"><summary>查看面试参考材料（${Object.keys(task.sources).length} 条）</summary>${Object.values(task.sources).map(s => `<article><h4>${esc(s.title)}</h4><pre>${esc(s.text)}</pre></article>`).join('')}</details>`;
  $('interview-answer-form')?.addEventListener('submit', event => {
    event.preventDefault();
    action('answer', Object.fromEntries(new FormData(event.currentTarget)));
  });
}

async function list() {
  const data = await api('/tasks');
  $('interview-history').innerHTML = data.tasks.map(t => `<button type="button" class="agent-history-item ${selected === t.id ? 'selected' : ''}" data-interview-task="${esc(t.id)}"><strong>${esc(t.input.title)}</strong><span>${esc(states[t.status] || t.status)}</span><small>${esc(t.created_at.slice(0,16).replace('T',' '))}</small></button>`).join('') || '<p class="agent-caption">面试记录会保存在这台电脑。</p>';
  return data.tasks;
}

async function detail(force = false) {
  clearTimeout(timer);
  if (!selected) return;
  const id = selected, ticket = ++sequence;
  const task = await api('/tasks/' + encodeURIComponent(id));
  if (selected !== id || ticket !== sequence) return;
  // Keep an unsent answer intact when navigating away and back or refreshing history.
  if (force || current?.id !== id || current?.status !== task.status || !$('interview-answer-form')) render(task);
  if (task.status === 'running') timer = setTimeout(() => detail().catch(e => toast(e.message,'err')), 1600);
  else await list();
}

async function action(name, payload = {}) {
  if (busy || !selected || !ready) return;
  if (name === 'follow_up') { name = 'next'; payload = {mode:'follow_up'}; }
  if (name === 'finish' && document.querySelector('#interview-answer-form textarea')?.value?.trim()) {
    toast('请先提交正在编辑的回答，再结束面试', 'err'); return;
  }
  busy = true;
  const id = selected;
  $('interview-detail').querySelectorAll('button').forEach(b => b.disabled = true);
  try {
    await api(`/tasks/${encodeURIComponent(id)}/${name}`, payload);
    if (name === 'todos') { toast('练习已加入待办，重复点击不会重复创建','ok'); window.dispatchEvent(new Event('todo-changed')); }
    if (selected === id) await detail(true);
  } catch (e) { toast(e.message,'err'); }
  finally { busy = false; $('interview-detail').querySelectorAll('button').forEach(b => b.disabled = !ready); }
}

async function options() {
  const results = await Promise.all([fetch('/api/job-agent/tasks'), fetch('/api/resume/list')]);
  if (results.some(r => !r.ok)) throw new Error('无法加载当前账号的岗位或简历');
  const [jobs, resumes] = await Promise.all(results.map(r => r.json()));
  const select = $('interview-job'), previous = select.value;
  select.innerHTML = '<option value="">手动填写岗位</option>' + jobs.tasks.filter(t => t.status === 'completed').map(t => `<option value="${esc(t.id)}">${esc(t.input.title)}</option>`).join('');
  select.value = previous;
  const resume = $('interview-resume'), oldResume = resume.value;
  resume.innerHTML = '<option value="">不选简历，使用岗位和相关记忆</option>' + resumes.resumes.map(r => `<option value="${esc(r.id)}">${esc(r.name)}</option>`).join('');
  resume.value = oldResume;
  syncJob();
}

function syncJob() {
  const manual = !$('interview-job').value;
  for (const id of ['interview-title','interview-jd']) { $(id).required = manual; $(id).disabled = !manual; }
  $('interview-manual').hidden = !manual;
}

export function initInterviewAgent() {
  $('interview-start').disabled = true;
  $('interview-backend-retry').addEventListener('click', loadInterviewAgent);
  $('interview-job').addEventListener('change', syncJob);
  $('interview-form').addEventListener('submit', async event => {
    event.preventDefault(); if (busy || !ready) return;
    busy = true; $('interview-start').disabled = true;
    try {
      const payload = Object.fromEntries(new FormData(event.currentTarget)); payload.rounds = Number(payload.rounds);
      const task = await api('/tasks', payload); selected = task.id; current = null;
      await detail(true); await list();
    } catch (e) { toast(e.message,'err'); }
    finally { busy = false; $('interview-start').disabled = !ready; }
  });
  $('interview-detail').addEventListener('click', event => {
    const b = event.target.closest('[data-interview-action]'); if (b) action(b.dataset.interviewAction);
  });
  $('interview-history').addEventListener('click', event => {
    const b = event.target.closest('[data-interview-task]');
    if (b && !busy) { selected = b.dataset.interviewTask; detail(true).catch(e => toast(e.message,'err')); }
  });
  $('interview-refresh').addEventListener('click', () => loadInterviewAgent().catch(e => toast(e.message,'err')));
  window.addEventListener('start-job-interview', async event => {
    document.querySelector('.side-item[data-view="interview"]').click();
    try { await options(); $('interview-job').value = event.detail.id; syncJob(); $('interview-start').focus(); }
    catch (e) { toast(e.message,'err'); }
  });
}

export async function loadInterviewAgent() {
  try {
    if (!await checkBackend()) { clearTimeout(timer); return; }
    await options(); const tasks = await list();
    if (!selected && tasks.length) selected = tasks[0].id;
    await detail();
  } catch (e) { toast(e.message,'err'); }
}
