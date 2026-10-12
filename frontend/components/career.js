import {esc, toast} from './ui.js';
import {roleReview, roleSelection} from './resume-role-review.js';
import {loadResumeView} from './resume.js?v=pm53';
import {setJobContext, loadJobAgent, openJobAgent} from './job-agent.js?v=pm53';
import {setInterviewContext, loadInterviewAgent, openInterviewAgent} from './interview-agent.js?v=pm53';

const $ = id => document.getElementById(id);
const status = {running:'执行中',completed:'已完成',waiting_input:'等待回答',waiting_review:'查看反馈',failed:'执行失败',interrupted:'可继续',paused:'已暂停',cancelled:'已取消',created:'已创建'};
let jobs = [], unlinked = [], selected = '', current = null, tab = 'overview', ready = false;
let editing = '', request = 0, busy = false, loadingJob = false, openResume = '', pendingSource = '', feedback = null;
const selections = new Map();
const upgrade = '当前后台尚未加载求职工作台，请手动重启本地后台后刷新；已有简历与面试记录仍保存在本机。';

async function api(path, body, method = 'POST') {
  const response = await fetch('/api/career' + path, body === undefined ? {} : {method,headers:{'content-type':'application/json'},body:JSON.stringify(body)});
  const data = await response.json();
  if (!response.ok) throw new Error(response.status === 404 && data.detail === 'Not Found' ? upgrade : typeof data.detail === 'string' ? data.detail : '请求失败，请检查输入');
  return data;
}
const options = (resumes, empty) => `<option value="">${esc(empty)}</option>${resumes.map(r=>`<option value="${esc(r.id)}">${esc(r.name)}</option>`).join('')}`;

function controls() {
  for (const id of ['career-analyze','career-research','career-prepare','interview-start','career-resume-generate','career-resume-blank']) $(id).disabled = busy || loadingJob || !ready || !current;
  $('career-resume-clone').disabled = busy || loadingJob || !ready || !current || !current.resumes.some(r=>r.id === openResume);
  $('career-new').disabled = !ready || busy || loadingJob;
  $('career-job-list').querySelectorAll('button').forEach(b=>b.disabled = busy || loadingJob);
}

function rail() {
  $('career-job-count').textContent = `${jobs.length} 个`;
  $('career-job-list').innerHTML = jobs.map(j=>`<button class="career-job ${j.id===selected?'selected':''}" data-career-job="${esc(j.id)}"><span class="career-job-mark">${esc(j.input.title.slice(0,1))}</span><span><strong>${esc(j.input.title)}</strong><small>${j.resume_count ?? j.resume_ids.length} 个简历版本 · ${j.interview_ids.length} 场面试</small></span></button>`).join('') || '<p class="agent-caption">新建一个岗位，或先打开历史简历。</p>';
  $('career-unlinked-count').textContent = `(${unlinked.length})`;
  $('career-unlinked-list').innerHTML = unlinked.map(r=>`<article class="career-library-item"><button class="career-link" data-career-resume="${esc(r.id)}">${esc(r.name)}</button>${current?`<button class="sb-btn" data-career-link="${esc(r.id)}">关联到本岗位</button>`:''}</article>`).join('') || '<p class="agent-caption">历史简历均已关联到岗位。</p>';
}

function versionOptions() {
  const rows = current ? current.resumes : unlinked;
  const select = $('career-resume-version');
  select.innerHTML = rows.map(r=>`<option value="${esc(r.id)}">${esc(r.name)}</option>`).join('') || '<option value="">暂无简历版本</option>';
  select.value = rows.some(r=>r.id===openResume) ? openResume : rows[0]?.id || '';
  for (const [id, empty] of [['interview-resume','不选简历，使用岗位相关经历'],['career-analysis-resume','仅从记忆库与本岗位准备材料中筛选']]) {
    const el = $(id), previous = el.value;
    el.innerHTML = options(current?.resumes || [], empty);
    el.value = rows.some(r=>r.id===previous) ? previous : current?.selected_resume_id || '';
  }
}

function context() {
  $('career-context').innerHTML = current ? `<div><span class="agent-eyebrow">当前岗位</span><h2>${esc(current.input.title)}</h2><p>${current.input.jd ? '岗位要求已保存，简历与面试共用这份信息' : '可以先编辑简历；分析或面试前补充、调查岗位要求'}</p></div><button class="sb-btn" data-career-action="edit">编辑岗位</button>` : '<div><span class="agent-eyebrow">从你的下一步开始</span><h2>让每一份申请都有准备</h2><p>新建岗位组织申请，也可以直接打开历史简历继续编辑。</p></div>';
  $('career-jd-preview').textContent = current?.input.jd || '暂未提供职责，可选择公开调查并核对资料。';
  $('career-research').hidden = !!current?.input.jd.trim();
}

function overview() {
  const box = $('career-overview');
  if (!current) {
    box.innerHTML = `<div class="career-welcome"><img src="/static/assets/sleepy-cat.png" alt=""><span class="agent-eyebrow">A LITTLE PREPARATION, A NEW POSSIBILITY</span><h2>从一个岗位，走向下一段经历</h2><p>岗位分析、简历制作和模拟面试已整合在这里。<br>选择左侧岗位，或新建你的下一份申请。</p><button class="sb-btn primary" data-career-action="new">＋ 新建岗位</button>${unlinked.length?'<button class="sb-btn" data-career-action="resume">继续编辑历史简历</button>':''}</div>`;
    return;
  }
  const latest = current.resumes[0], completed = current.interviews.filter(t=>t.status==='completed');
  const gaps = current.plan?.gaps || current.jobs.at(-1)?.materials?.gaps || latest?.career?.gaps || [];
  box.innerHTML = `<div class="career-next"><div><span class="agent-eyebrow">下一步</span><h2>${!latest?'把相关经历放到合适的位置':!completed.length?'用一次面试，检验简历里的表达':'把练习中的发现，带回下一份版本'}</h2><p>${!latest?'核对职责与素材后生成独立岗位版，也可以关联、编辑已有简历。':!completed.length?'岗位信息自动复用，你可以指定参考版本、从任何一步开始。':'回看反馈，修改真实经历的表达，再安排接下来的练习。'}</p></div><button class="sb-btn primary" data-career-action="${!latest?'analysis':!completed.length?'interview':'feedback'}">${!latest?'分析岗位与素材':!completed.length?'开始面试练习':'查看改进建议'} →</button></div>
    <div class="career-metrics"><button data-career-action="analysis"><small>岗位材料</small><strong>${current.plan?'已分析':'待梳理'}</strong><span>${current.selection?'素材取舍已确认':'查看匹配与取舍'}</span></button><button data-career-action="resume"><small>简历版本</small><strong>${current.resumes.length}<em>份</em></strong><span>${esc(latest?.name || '关联历史简历或制作岗位版')}</span></button><button data-career-action="interview"><small>面试练习</small><strong>${completed.length}<em>场完成</em></strong><span>${current.interviews.length} 场记录保留在本岗位</span></button></div>
    <div class="career-overview-grid"><section class="agent-card"><h3>待补充与需要加强</h3>${gaps.length?`<ul>${gaps.map(g=>`<li>${esc(g)}</li>`).join('')}</ul>`:'<p class="agent-caption">岗位分析后会显示材料缺口；不强制加入无关项目。</p>'}${completed.at(-1)?.report?.gaps?.slice(0,3).map(g=>`<p>面试 · ${esc(g.topic)}：${esc(g.improvement)}</p>`).join('') || ''}<button class="sb-btn" data-career-action="analysis">查看材料取舍</button></section><section class="agent-card"><h3>最近记录</h3>${current.resumes.slice(0,3).map(r=>`<button class="career-record" data-career-resume="${esc(r.id)}"><span>简历版本</span><strong>${esc(r.name)}</strong><small>打开编辑 →</small></button>`).join('')}${current.interviews.slice(-3).reverse().map(t=>`<button class="career-record" data-career-interview="${esc(t.id)}"><span>面试 · ${esc(status[t.status]||t.status)}</span><strong>${t.turns.filter(t=>t.review).length} 题已有反馈${t.practice_only?' · 重答练习':''}</strong><small>继续查看 →</small></button>`).join('') || (!latest?'<p class="agent-caption">准备材料、简历和面试记录会集中显示在这里。</p>':'')}</section></div>
    <section class="agent-card career-plan-card"><div class="agent-section-heading"><h3>准备与练习计划</h3><button class="sb-btn" data-career-action="todos">打开待办</button></div>${current.plans.map(plan=>`<details><summary>${esc(plan.title)} · ${plan.items.length} 项${plan.saved?' · 已加入待办':''}</summary><div class="agent-plan">${plan.items.map(p=>`<article><span>${plan.kind==='job'?`第 ${Number(p.day)} 天`:`第 ${Number(p.round)} 题 · ${esc(p.priority==='high'?'优先补齐':p.priority==='advanced'?'进阶练习':'继续巩固')}`}</span><strong>${esc(p.title)}</strong><p>${esc(p.notes)}</p></article>`).join('')}</div><button class="sb-btn" data-career-plan="${esc(plan.id)}" data-kind="${esc(plan.kind)}">${plan.saved?'再次核对待办':'将这组计划加入待办'}</button></details>`).join('') || '<p class="agent-caption">深入准备和面试总结的计划会汇总到这里，重复加入不会重复创建。</p>'}</section>`;
}

function review() {
  const box = $('career-role-review'), plan = current?.plan;
  if (plan && box.dataset.plan === plan.id) return;
  box.dataset.plan = plan?.id || '';
  box.innerHTML = plan ? `${roleReview(plan)}<div class="career-confirm"><p class="agent-caption">确认一次取舍，直接生成岗位简历；编辑、导出和面试沿用此版本。</p><button id="career-confirm-resume" class="sb-btn primary">确认取舍并生成岗位版</button></div>` : '<p class="agent-caption">先分析职责与真实素材；你可以取消建议项，也可以保留暂未具备的能力缺口。</p>';
  const chosen = plan && (selections.get(plan.id) || current.selection);
  if (chosen) {
    box.querySelectorAll('[data-role-material]').forEach(el=>el.checked = chosen.selected_ids.includes(el.dataset.roleMaterial));
    const checkbox = box.querySelector('[data-role-research]'); if (checkbox) checkbox.checked = chosen.confirmed_research;
  }
}

function remember() {
  if (current?.plan && $('career-role-review').querySelector('[data-role-review]')) selections.set(current.plan.id, roleSelection($('career-role-review')));
}

async function refreshList(sync = false) {
  if (sync) await api('/sync', {});
  const result = await api('/jobs'); jobs = result.jobs; unlinked = result.unlinked_resumes;
  rail();
}

async function selectJob(id) {
  remember();
  const ticket = ++request;
  selected = id; loadingJob = true; controls();
  try {
  const row = id ? await api('/jobs/' + encodeURIComponent(id)) : null;
  if (ticket !== request) return;
  const changed = current?.id !== id;
  current = row;
  if (changed) { feedback = null; $('career-feedback').hidden = true; $('career-role-review').dataset.plan = ''; }
  setJobContext(row?.job_ids || []); setInterviewContext(row?.interview_ids || []);
  context(); versionOptions(); overview(); review(); rail(); controls();
  if (tab==='resume' && changed) openVersion($('career-resume-version').value);
  if (tab==='interview') await loadInterviewAgent();
  if (tab==='analysis') await loadJobAgent();
  } finally {if(ticket===request){loadingJob=false;controls();}}
}

async function setTab(name) {
  if (!['overview','analysis','resume','interview'].includes(name)) return;
  if (!current && ['analysis','interview'].includes(name)) { toast('先选择或新建岗位，岗位信息只需填写一次','err'); return; }
  remember(); tab = name;
  document.querySelectorAll('[data-career-tab]').forEach(b=>{b.classList.toggle('active',b.dataset.careerTab===tab);b.setAttribute('aria-current',b.dataset.careerTab===tab?'page':'false');});
  document.querySelectorAll('.career-pane').forEach(p=>p.hidden=p.id!==`career-pane-${tab}`);
  if (name==='resume') { if (!openResume || !current?.resumes.some(r=>r.id===openResume)) openVersion($('career-resume-version').value); else loadResumeView(openResume, selected, current?.input.jd || ''); }
  if (name==='analysis') { review(); await loadJobAgent(); }
  if (name==='interview') await loadInterviewAgent();
  if (name==='overview' && selected) await selectJob(selected);
}

function openVersion(id) {
  openResume = id || '';
  const empty = current && !id;
  $('career-resume-empty').hidden = !empty;
  $('resume-frame').parentElement.hidden = !!empty;
  if (empty) {controls();return;}
  if (id) $('career-resume-version').value = id;
  loadResumeView(id || '', selected, current?.input.jd || ''); controls();
}

function jobDialog(id = '', defaults = {}) {
  if (!ready || busy || loadingJob) return;
  editing = id;
  const form = $('career-job-form'); form.reset();
  const input = id ? current.input : defaults;
  for (const key of ['title','jd','direction','goal']) if (input[key] != null) form.elements[key].value = input[key];
  $('career-dialog-title').textContent = id ? '编辑本岗位' : '新建岗位';
  $('career-dialog-error').hidden = true;
  $('career-job-dialog').showModal(); form.elements.title.focus();
}

async function run(fn) {
  if (busy || loadingJob || !ready) return;
  busy = true; controls();
  try { await fn(); }
  catch (error) { toast(error.message,'err'); }
  finally { busy = false; controls(); }
}

async function analyze(research = false) {
  if (!selected) return;
  remember(); const identity = selected;
  await run(async()=>{
    const plan = await api(`/jobs/${identity}/analyze`, {research,resume_id:$('career-analysis-resume').value});
    if (identity !== selected) return;
    current.plan = plan; current.selection = null;
    $('career-role-review').dataset.plan = ''; review(); overview();
    toast('岗位与素材已分析，请核对一次取舍后生成','ok');
  });
}

async function generate() {
  if (!selected || !current?.plan) return;
  const identity = selected, selection = roleSelection($('career-role-review'));
  if (current.plan.research && !selection.confirmed_research) { toast('请先核对调查来源并确认采用岗位要求','err'); return; }
  await run(async()=>{
    await $('resume-frame').contentWindow?.pmFlushAccount?.();
    const result = await api(`/jobs/${identity}/resume`, selection);
    await refreshList();
    if (selected === identity) { await selectJob(identity); await setTab('resume'); openVersion(result.resume_id); }
    toast('岗位简历已保存为独立版本','ok');
  });
}

async function showFeedback(interviewId = '') {
  if (!current) return;
  await $('resume-frame').contentWindow?.pmFlushAccount?.();
  await selectJob(selected); await setTab('interview');
  const completed = current.interviews.filter(t=>t.status==='completed');
  if (!completed.length || !current.resumes.length) { toast('完成一场面试并关联简历后，可核对改进建议','err'); return; }
  const box = $('career-feedback'); box.hidden = false;
  box.innerHTML = `<h2>把面试反馈带回简历</h2><p class="agent-caption">选择目标版本，核对反馈并修改真实经历的表达，确认后另存新版本。</p><div class="agent-answer-options"><label>面试记录<select id="career-feedback-interview">${completed.map(t=>`<option value="${esc(t.id)}">${esc(t.created_at.slice(0,16).replace('T',' '))}${t.practice_only?' · 重答':''}</option>`).join('')}</select></label><label>需要改进的简历<select id="career-feedback-resume">${current.resumes.map(r=>`<option value="${esc(r.id)}">${esc(r.name)}</option>`).join('')}</select></label></div><button class="sb-btn career-actions" id="career-feedback-load">加载改进建议</button><div id="career-feedback-preview"></div>`;
  $('career-feedback-interview').value = interviewId || completed.at(-1).id;
  $('career-feedback-resume').value = current.resumes.some(r=>r.id===openResume) ? openResume : current.selected_resume_id || current.resumes[0].id;
  box.scrollIntoView({behavior:'smooth',block:'start'});
}

async function loadFeedback() {
  const identity = selected, interviewId = $('career-feedback-interview').value, resumeId = $('career-feedback-resume').value;
  await run(async()=>{
    await $('resume-frame').contentWindow?.pmFlushAccount?.();
    const result = await api(`/jobs/${identity}/feedback/${encodeURIComponent(interviewId)}/${encodeURIComponent(resumeId)}`);
    if (identity !== selected) return;
    feedback = result;
    $('career-feedback-preview').innerHTML = `<p>${esc(result.note)}</p>${result.gaps.map(g=>`<article class="agent-point"><strong>第 ${Number(g.round)} 题 · ${esc(g.topic)}</strong><p>${esc(g.improvement)}</p><details><summary>查看回答依据</summary>${g.evidence.map(e=>`<blockquote>${esc(e.quote)}</blockquote><p>${esc(e.comment)}</p>`).join('')}</details></article>`).join('') || '<p>本次未发现明显薄弱维度，可结合逐题反馈继续精炼表达。</p>'}
      <label>选择要修改的表达<select id="career-feedback-field"><option value="">请选择与反馈相关的经历栏目</option>${result.fields.map((f,i)=>`<option value="${i}">${esc(f.label)}</option>`).join('')}</select></label><div id="career-feedback-editor" hidden><h4>原始表达</h4><pre id="career-feedback-before"></pre><label>核对并修改<textarea id="career-feedback-after" rows="7" maxlength="20000"></textarea></label><label class="career-check"><input type="checkbox" id="career-feedback-confirm">我已核对修改内容，全部来自真实经历</label><button id="career-feedback-save" class="sb-btn primary">确认并另存面试改进版</button></div>${!result.fields.length?'<p>这份版本暂无可修改的经历描述，请先在简历编辑器补充真实素材。</p>':''}`;
  });
}

export function initCareer() {
  $('career-new').onclick = ()=>jobDialog();
  $('career-refresh').onclick = ()=>loadCareer().catch(e=>toast(e.message,'err'));
  $('career-dialog-cancel').onclick = ()=>$('career-job-dialog').close();
  $('career-job-dialog').addEventListener('close', ()=>pendingSource = '');
  $('career-job-form').addEventListener('submit', async event=>{
    event.preventDefault(); const form = event.currentTarget, payload = Object.fromEntries(new FormData(form)); delete payload[''];
    const source = pendingSource;
    await run(async()=>{
      const row = await api(editing ? `/jobs/${editing}` : '/jobs', payload, editing ? 'PUT' : 'POST');
      if (source) await api(`/jobs/${row.id}/link-resume`, {resume_id:source});
      $('career-job-dialog').close(); await refreshList(); await selectJob(row.id);
      await setTab('analysis');
    });
  });
  $('career-jd-file').addEventListener('change', async event=>{
    const file = event.target.files[0]; if (!file) return;
    await run(async()=>{
      const body = new FormData(); body.append('file',file);
      const response = await fetch('/api/job-agent/extract-jd',{method:'POST',body}); const result = await response.json();
      if (!response.ok) throw new Error(result.detail || '岗位文档解析失败');
      $('career-job-form').elements.jd.value = result.text; toast('岗位文字已填入，请核对后保存','ok');
    }); event.target.value = '';
  });
  $('career-analyze').onclick = ()=>analyze(); $('career-research').onclick = ()=>analyze(true);
  $('career-resume-generate').onclick = ()=>setTab('analysis');
  $('career-resume-version').onchange = event=>openVersion(event.target.value);
  $('career-resume-blank').onclick = ()=>run(async()=>{
    const identity = selected;
    const result = await api(`/jobs/${identity}/blank-resume`,{});
    await refreshList();if(selected===identity){await selectJob(identity);openVersion(result.resume_id);}
  });
  $('career-resume-clone').onclick = ()=>run(async()=>{
    const identity = selected, source = openResume;
    await $('resume-frame').contentWindow?.pmFlushAccount?.();
    const result = await api(`/jobs/${identity}/clone-resume`,{resume_id:source});
    await refreshList(); if (selected===identity) {await selectJob(identity); openVersion(result.resume_id);}
  });
  $('interview-resume').onchange = event=>run(async()=>{const result = await api(`/jobs/${selected}/reference`,{resume_id:event.target.value});current.selected_resume_id=result.selected_resume_id;});
  $('career-prepare').onclick = ()=>run(async()=>{
    const identity = selected, task = await api(`/jobs/${identity}/prepare`,{});
    await refreshList(); if (selected===identity) {await selectJob(identity); $('career-advanced')?.setAttribute('open',''); await openJobAgent(task.id);}
  });
  $('interview-start').onclick = ()=>run(async()=>{
    const identity = selected, task = await api(`/jobs/${identity}/interview`,{rounds:Number($('career-rounds').value),resume_id:$('interview-resume').value});
    await refreshList(); if (selected===identity) {await selectJob(identity); await openInterviewAgent(task.id);}
  });
  $('view-career').addEventListener('click', async event=>{
    const button = event.target.closest('button'); if (!button || button.disabled) return;
    try {
      if (button.dataset.careerTab) await setTab(button.dataset.careerTab);
      if (button.dataset.careerJob) await selectJob(button.dataset.careerJob);
      if (button.dataset.careerResume) await openCareer('resume',button.dataset.careerResume);
      if (button.dataset.careerInterview) {await setTab('interview'); await openInterviewAgent(button.dataset.careerInterview);}
      if (button.dataset.careerLink) await run(async()=>{await api(`/jobs/${selected}/link-resume`,{resume_id:button.dataset.careerLink});await refreshList();await selectJob(selected);});
      if (button.dataset.careerAction==='new') jobDialog();
      if (button.dataset.careerAction==='edit' && current) jobDialog(selected);
      if (['analysis','resume','interview'].includes(button.dataset.careerAction)) await setTab(button.dataset.careerAction);
      if (button.dataset.careerAction==='feedback') await showFeedback();
      if (button.dataset.careerAction==='todos') window.dispatchEvent(new CustomEvent('open-agent-tool',{detail:{view:'todos'}}));
      if (button.dataset.careerPlan) await run(async()=>{
        const prefix = button.dataset.kind==='job'?'job-agent':'interview-agent';
        const response = await fetch(`/api/${prefix}/tasks/${encodeURIComponent(button.dataset.careerPlan)}/todos`,{method:'POST',headers:{'content-type':'application/json'},body:'{}'});
        const result = await response.json(); if (!response.ok) throw new Error(result.detail || '保存待办失败');
        toast('计划已加入待办，重复保存不会重复创建','ok');window.dispatchEvent(new Event('todo-changed'));await selectJob(selected);
      });
      if (button.id==='career-confirm-resume') await generate();
      if (button.id==='career-feedback-load') await loadFeedback();
      if (button.id==='career-feedback-save') await run(async()=>{
        const field = feedback?.fields[Number($('career-feedback-field').value)];
        if (!field || !feedback) return;
        await $('resume-frame').contentWindow?.pmFlushAccount?.();
        const result = await api(`/jobs/${selected}/feedback`,{...feedback,fields:undefined,gaps:undefined,note:undefined,confirmed:$('career-feedback-confirm').checked,edits:[{path:field.path,before:field.before,after:$('career-feedback-after').value}]});
        await refreshList();await selectJob(selected);await setTab('resume');openVersion(result.resume_id);toast('改进版已保存，源版本保留','ok');
      });
    } catch (error) {toast(error.message,'err');}
  });
  $('career-feedback').addEventListener('change',event=>{
    if (['career-feedback-resume','career-feedback-interview'].includes(event.target.id)) {feedback=null;$('career-feedback-preview').innerHTML='';}
    if (event.target.id==='career-feedback-field') {
      const field = event.target.value===''?null:feedback?.fields[Number(event.target.value)];
      $('career-feedback-editor').hidden = !field;
      if (field) {$('career-feedback-before').textContent=field.before;$('career-feedback-after').value=field.before;$('career-feedback-confirm').checked=false;}
    }
  });
  window.addEventListener('start-job-interview',event=>openCareer('agent',event.detail.id,'interview').catch(e=>toast(e.message,'err')));
  window.addEventListener('career-request-analysis',event=>openCareer('agent',event.detail.id,'analysis').catch(e=>toast(e.message,'err')));
  window.addEventListener('career-request-feedback',event=>showFeedback(event.detail.id).catch(e=>toast(e.message,'err')));
  window.addEventListener('career-record-changed',async()=>{
    if (!ready) return;
    const identity = selected;
    try {
      await refreshList(true);
      if (current && identity === selected) {
        const value = await api('/jobs/'+identity);
        if (identity === selected) {current=value;overview();}
      }
    } catch(error) {toast(error.message,'err');}
  });
  window.addEventListener('message',async event=>{
    const frame = $('resume-frame');
    if (event.origin!==location.origin || event.source!==frame.contentWindow) return;
    if (event.data?.type==='pm:resume-mutated') {
      try {
        const {jobId,resumeId,action}=event.data;
        if (action==='created'&&jobId) await api(`/jobs/${encodeURIComponent(jobId)}/link-resume`,{resume_id:resumeId});
        await refreshList();if(current)await selectJob(selected);
        if (action==='created' && (!jobId||jobId===selected)) openVersion(resumeId);
        if (action==='deleted') openVersion($('career-resume-version').value);
      } catch(error){toast(error.message,'err');}
      return;
    }
    if(event.data?.type!=='pm:career-action')return;
    if(document.body.dataset.view !== 'career') document.querySelector('.side-item[data-view="career"]').click();
    if (event.data.action==='interview') {
      await refreshList(true);
      const owner = jobs.find(j=>j.resume_ids.includes(event.data.resumeId));
      if (owner) {await selectJob(owner.id);await setTab('interview');$('interview-resume').value=event.data.resumeId;}
      else toast('请先将这份简历关联到岗位，再开始面试','err');
      return;
    }
    if (event.data.action==='analyze') {
      const rid = event.data.resumeId;
      await refreshList(true);
      const owner = jobs.find(j=>j.resume_ids.includes(rid));
      if (owner) {await selectJob(owner.id);$('career-analysis-resume').value=rid;await setTab('analysis');}
      else {pendingSource=rid;jobDialog('',{title:event.data.title || '',jd:event.data.jd || ''});}
    }
  });
  context();overview();controls();
}

export async function loadCareer() {
  try {
    const cap = await api('/capabilities'); ready = !!cap.workspace;
    if (!ready) throw new Error(upgrade);
    $('career-notice').hidden = true;
    await refreshList(true);
    const id = jobs.some(j=>j.id===selected) ? selected : jobs[0]?.id || '';
    await selectJob(id);
  } catch (error) {ready=false;$('career-notice').hidden=false;$('career-notice').textContent=error.message;}
  controls();
}

export async function openCareer(view = 'career', identity = '', target = '') {
  await loadCareer();
  if (!ready) return;
  const key = view==='agent'?'job_ids':view==='interview'?'interview_ids':'resume_ids';
  const owner = identity && jobs.find(j=>j[key].includes(identity) || (view==='career'&&j.id===identity));
  if (owner) await selectJob(owner.id);
  else if (identity && view==='resume') await selectJob('');
  if (view==='resume') {await setTab('resume');if (identity) openVersion(identity);}
  if (view==='agent') {await setTab(target || 'analysis');if(identity&&!target){document.querySelector('.career-advanced').open=true;await openJobAgent(identity);}}
  if (view==='interview') {await setTab('interview');if(identity)await openInterviewAgent(identity);}
  if (view==='career'&&target) await setTab(target);
}
