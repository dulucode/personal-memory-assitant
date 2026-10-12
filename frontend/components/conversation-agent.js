import { esc, toast } from './ui.js';

const $=id=>document.getElementById(id);
const states={running:'正在执行',waiting_approval:'等待确认',waiting_input:'需要补充',completed:'已完成',failed:'执行失败',paused:'已暂停',interrupted:'运行中断',cancelled:'已取消'};
const labels={search_memory:'检索记忆',list_todos:'查询待办',create_todo:'创建待办',write_memory:'保存记忆',prepare_resume:'准备简历草稿',commit_resume:'保存简历',export_resume:'导出简历',prepare_ppt:'准备PPT大纲',generate_ppt:'生成PPT',start_job:'求职准备',start_interview:'模拟面试',read_skill_file:'读取技能资料',run_script:'执行技能脚本',save_skill:'保存新技能'};
let selected=null,timer=null,ready=false,skill='',skills=[],sequence=0,busy=false,renderedStatus='';
const upgrade='当前后台尚未加载对话 Agent 和 Skill 功能，请重启后台后刷新；普通对话仍可使用。';

async function api(path,body){
 const r=await fetch('/api/conversation-agent'+path,body===undefined?{}:{method:'POST',headers:{'content-type':'application/json'},body:JSON.stringify(body)});
 const j=await r.json();if(!r.ok)throw new Error(r.status===404&&j.detail==='Not Found'?upgrade:typeof j.detail==='string'?j.detail:'请求失败，请检查输入');return j;
}

function links(result){
 if(!result||typeof result!=='object')return '';
 if(Array.isArray(result))return result.map(links).join('');
 const download=typeof result.download==='string'&&result.download.startsWith('/api/')?`<a class="sb-btn" href="${esc(result.download)}" download>下载成品</a>`:'';
 const view=result.view&&['resume','ppt','agent','interview'].includes(result.view)?`<button class="sb-btn" data-agent-view="${esc(result.view)}" data-id="${esc(result.resume_id||result.job_task_id||result.interview_task_id||'')}">${result.view==='resume'?'打开已保存简历 · 完善项目':'打开对应功能'}</button>`:'';
 const attachments=Array.isArray(result.attachments)?result.attachments.map(a=>typeof a.file_id==='string'?`<a class="sb-btn" href="/api/attachments/${encodeURIComponent(a.file_id)}" download>${esc(a.filename)}</a>`:'').join(''):'';
 return download+view+attachments+(Array.isArray(result.outputs)?result.outputs.map(o=>typeof o.download==='string'&&o.download.startsWith('/api/')?`<a class="sb-btn" href="${esc(o.download)}" download>${esc(o.name)}</a>`:'').join(''):'');
}

function draftPreview(draft){
 if(draft.kind==='ppt')return `<h3>${esc(draft.outline.title||'PPT大纲')}</h3>`+(draft.outline.slides||[]).map((s,i)=>`<article class="agent-point"><strong>${i+1}. ${esc(s.title)}</strong><p>${esc(s.core||s.need||'')}</p></article>`).join('');
 const state=draft.state,info=state.personalInfo||{};
 let html=`<h3>${esc(info.name||'简历草稿')} · ${esc(info.applicationPosition||draft.name)}</h3>`;
 for(const [key,label] of [['education','教育'],['workExperience','工作经历'],['skills','技能'],['projects','项目'],['honors','荣誉']]){
  const items=Array.isArray(state[key])?state[key]:[];
  if(!items.length)continue;
  html+=`<h4>${label}</h4>`+items.map(item=>`<article class="agent-point"><strong>${esc(item.projectName||item.company||item.school||item.skillName||item.honorName||'')}</strong><p>${esc([item.position,item.role,item.description].filter(v=>typeof v==='string'&&v).join('\n'))}</p>${Array.isArray(item.blocks)?item.blocks.map(b=>`<p>${esc(b.label||b.key||'')}：${esc(b.text||'')}</p>`).join(''):''}</article>`).join('');
 }
 if(state.pendingProjects?.length)html+=`<p>还有 ${state.pendingProjects.length} 个项目需要补充真实事实，可保存后到简历工作台完善。</p>`;
 return html;
}

function render(task){
 const box=$('chat-agent-task'),pending=task.status==='waiting_approval'?task.pending:null;
 renderedStatus=task.status;
 const resumable=['waiting_input','failed','paused','interrupted'].includes(task.status);
 box.hidden=false;
 box.innerHTML=`<div class="agent-section-heading"><strong>对话 Agent · ${esc(states[task.status]||task.status)}</strong><a class="sb-btn" href="/api/conversation-agent/tasks/${encodeURIComponent(task.id)}/download" download>下载执行记录</a></div>
 <p class="agent-caption">${esc(task.input.text)}${task.input.skill?` · Skill：${esc(task.input.skill)}`:''} · ${task.input.permission==='full'?'完全访问':'需要批准'}</p>
 ${task.error?`<p class="agent-notice">${esc(task.error)}</p>`:''}
 ${task.reply?`<p class="agent-reply">${esc(task.reply)}</p>`:''}
 ${task.observations.filter(o=>o.tool==='commit_resume'&&o.result?.resume_id).map(o=>`<section class="agent-notice"><p>简历已保存到当前账号的 AI 简历；待补充项目可在「项目经历」中展开编辑。</p>${links(o.result)}</section>`).join('')}
 ${task.tool_progress?`<p class="agent-notice">${esc(task.tool_progress.message)} · ${Number(task.tool_progress.pct||0)}%</p>`:''}
 ${pending?`<section class="agent-answer"><h3>确认${esc(labels[pending.tool]||pending.tool)}</h3><p>${esc(pending.reason)}</p><pre>${esc(JSON.stringify(pending.arguments,null,2))}</pre>
 ${pending.tool==='run_script'?`<p>脚本使用当前系统用户权限，可联网、安装依赖及访问项目之外的文件；此确认只针对本次脚本和参数。</p><p>任务技能版本：${esc(task.skill_info?.revision?.slice(0,12)||'')} <a class="sb-btn" href="/api/conversation-agent/tasks/${encodeURIComponent(task.id)}/skill-file?path=${encodeURIComponent(pending.arguments.path)}" download>查看本次脚本</a></p>`:''}
 ${task.draft?`${draftPreview(task.draft)}<details class="agent-sources"><summary>展开编辑草稿</summary><label>${task.draft.kind==='ppt'?'编辑大纲':'编辑简历草稿'}<textarea id="chat-agent-draft" rows="10">${esc(JSON.stringify(task.draft.kind==='ppt'?{outline:task.draft.outline}:{state:task.draft.state},null,2))}</textarea></label></details>`:''}
 <div class="agent-actions"><button class="sb-btn primary" data-agent-action="approve">确认并执行</button><button class="sb-btn" data-agent-action="reject">拒绝本次操作</button></div></section>`:''}
 ${resumable?`<form id="chat-agent-answer"><label>${task.question?esc(task.question):'补充要求或检查记录后继续'}<textarea name="answer" rows="3" maxlength="16000" ${task.status==='waiting_input'?'required':''}></textarea></label><button class="sb-btn" type="submit">继续任务</button></form>`:''}
 <div class="agent-actions">${!['completed','cancelled'].includes(task.status)?'<button class="sb-btn" data-agent-action="cancel">取消任务</button>':''}</div>
 ${task.observations.map(o=>`<details class="agent-point"><summary>${esc(labels[o.tool]||o.tool)} · 查看结果</summary><pre>${esc(JSON.stringify(o.result,null,2))}</pre><div class="agent-actions">${links(o.result)}</div></details>`).join('')}
 <details class="agent-events"><summary>规划与执行记录</summary><ol>${task.events.slice(-20).map(e=>`<li><div>${esc(e.message)}${e.reason?`<small>${esc(e.reason)}</small>`:''}</div></li>`).join('')}</ol></details>`;
 box.querySelectorAll('button').forEach(b=>b.disabled=busy);
 $('chat-agent-answer')?.addEventListener('submit',e=>{e.preventDefault();action('continue',Object.fromEntries(new FormData(e.currentTarget)));});
}

async function history(){
 const data=await api('/tasks');const previous=selected;
 $('chat-agent-history').innerHTML='<option value="">选择执行记录</option>'+data.tasks.map(t=>`<option value="${esc(t.id)}">${esc(states[t.status]||t.status)} · ${esc(t.input.text.slice(0,30))}</option>`).join('');
 if(previous)$('chat-agent-history').value=previous;
 return data.tasks;
}

async function detail(force=false){
 clearTimeout(timer);if(!selected)return;
 const id=selected,ticket=++sequence,task=await api('/tasks/'+encodeURIComponent(id));
 if(id!==selected||ticket!==sequence)return;
 if(force||task.status!==renderedStatus||!$('chat-agent-answer')&& !$('chat-agent-draft')||task.status==='running')render(task);
 if(task.status==='running')timer=setTimeout(()=>detail().catch(e=>toast(e.message,'err')),1400);else await history();
}

async function action(name,payload={}){
 if(busy||!selected)return;
 busy=true;$('chat-agent-task').querySelectorAll('button').forEach(b=>b.disabled=true);
 try{
  if(name==='approve'||name==='reject'){
   payload={approve:name==='approve'};
   if(name==='approve'&&$('chat-agent-draft'))payload.draft=JSON.parse($('chat-agent-draft').value);
   name='approve';
  }
  await api(`/tasks/${encodeURIComponent(selected)}/${name}`,payload);await detail(true);
  window.dispatchEvent(new Event('todo-changed'));
 }catch(e){toast(e instanceof SyntaxError?'草稿JSON格式无效，请检查后再确认':e.message,'err');}
 finally{busy=false;$('chat-agent-task').querySelectorAll('button').forEach(b=>b.disabled=false);}
}

async function loadSkills(){
 const response=await fetch('/api/skills');if(!response.ok)throw new Error(upgrade);
 skills=(await response.json()).skills;
 if(skill&&!skills.some(s=>s.name===skill&&s.enabled)){skill='';$('chat-skill-selected').textContent='未选择 Skill';}
}

function picker(input){
 const box=$('chat-skill-picker');const match=input.value.match(/^\/([\w-]*)\s*$/);
 if(!match){box.hidden=true;return;}
 const filtered=skills.filter(s=>s.name.toLowerCase().includes(match[1].toLowerCase()));
 box.hidden=false;
 box.innerHTML=filtered.map(s=>`<button type="button" data-skill="${esc(s.name)}" ${s.enabled?'':'disabled'}><strong>/${esc(s.name)}</strong><span>${esc(s.description)}${s.enabled?'':' · 已停用'}</span></button>`).join('')||'<p>还没有匹配的 Skill，请在「Skill 管理」中创建或导入。</p>';
}

export function initConversationAgent({input,button,appendMsg}){
 const toggle=$('chat-agent-mode');
 const hint=()=>{$('chat-mode-hint').textContent=ready&&toggle.checked?'从对话调用工具、执行本地 Skill':'说出的事会自动存入记忆库';};
 toggle.addEventListener('change',hint);
 async function initialize(){
  try{await api('/capabilities');ready=true;toggle.disabled=false;toggle.checked=true;$('chat-agent-unavailable').hidden=true;await loadSkills();const tasks=await history();if(!selected&&tasks.length)selected=tasks[0].id;await detail();}
  catch(e){ready=false;toggle.checked=false;toggle.disabled=true;$('chat-agent-unavailable').hidden=false;$('chat-agent-unavailable').textContent=upgrade;}
  hint();
 }
 void initialize();
 input.addEventListener('input',()=>picker(input));
 input.addEventListener('focus',()=>{loadSkills().then(()=>picker(input)).catch(()=>{});});
 input.addEventListener('keydown',e=>{
  const pickerBox=$('chat-skill-picker');if(pickerBox.hidden)return;
  if(e.key==='Escape'){pickerBox.hidden=true;e.preventDefault();}
  if(e.key==='ArrowDown'){pickerBox.querySelector('button:not(:disabled)')?.focus();e.preventDefault();}
  if(e.key==='Enter'){e.preventDefault();pickerBox.querySelector('button:not(:disabled)')?.click();}
 });
 $('chat-skill-picker').addEventListener('keydown',e=>{
  const buttons=[...e.currentTarget.querySelectorAll('button:not(:disabled)')],index=buttons.indexOf(document.activeElement);
  if(['ArrowDown','ArrowUp'].includes(e.key)){buttons[(index+(e.key==='ArrowDown'?1:-1)+buttons.length)%buttons.length]?.focus();e.preventDefault();}
  if(e.key==='Escape'){e.currentTarget.hidden=true;input.focus();}
 });
 $('chat-skill-picker').addEventListener('click',e=>{
  const b=e.target.closest('[data-skill]');if(!b||b.disabled)return;
  skill=b.dataset.skill;toggle.checked=true;hint();$('chat-skill-selected').textContent='/'+skill;input.value='';$('chat-skill-picker').hidden=true;input.focus();
 });
 $('chat-skill-clear').addEventListener('click',()=>{skill='';$('chat-skill-selected').textContent='未选择 Skill';});
 $('chat-agent-history').addEventListener('change',e=>{selected=e.target.value;if(!selected){clearTimeout(timer);sequence++;$('chat-agent-task').hidden=true;return;}detail(true).catch(e=>toast(e.message,'err'));});
 $('chat-agent-refresh').addEventListener('click',initialize);
 $('chat-agent-task').addEventListener('click',e=>{
  const view=e.target.closest('[data-agent-view]');if(view){window.dispatchEvent(new CustomEvent('open-agent-tool',{detail:{view:view.dataset.agentView,id:view.dataset.id}}));return;}
  const b=e.target.closest('[data-agent-action]');if(b)action(b.dataset.agentAction);
 });
 return {
  enabled:()=>ready&&toggle.checked,
  async reset(){
   if(ready){const rows=await api('/tasks');if(rows.tasks.some(t=>t.status==='running')){toast('Agent仍在执行，请等待完成或取消后再开始新对话','warn');return false;}}
   clearTimeout(timer);sequence++;selected=null;skill='';$('chat-agent-task').hidden=true;$('chat-agent-history').value='';$('chat-skill-picker').hidden=true;$('chat-skill-selected').textContent='未选择 Skill';return true;
  },
  async send(text,attachments){
   if(busy)return false;
   busy=true;button.disabled=input.disabled=true;
   appendMsg('user',text,false,attachments);
   try{
    const task=await api('/tasks',{text,attachments,skill,permission:$('chat-agent-permission').value});
    selected=task.id;await detail(true);await history();return true;
   }catch(e){appendMsg('assistant','任务未能启动：'+e.message);return false;}
   finally{busy=false;button.disabled=input.disabled=false;$('chat-agent-task').querySelectorAll('button').forEach(b=>b.disabled=false);}
  },
 };
}
