import { esc, toast } from './ui.js';
import { roleReview, roleSelection } from './resume-role-review.js';
import { mdToHtml } from './markdown.js';

const $=id=>document.getElementById(id);
const states={running:'正在执行',waiting_approval:'等待确认',waiting_input:'需要补充',completed:'已完成',failed:'执行失败',paused:'已暂停',interrupted:'运行中断',cancelled:'已取消'};
const labels={search_memory:'检索记忆',query_ai_news:'查询AI热点',list_todos:'查询待办',create_todo:'创建待办',create_todos:'创建通知待办',write_memory:'保存记忆',prepare_resume:'准备简历草稿',commit_resume:'保存简历',export_resume:'导出简历',prepare_ppt:'准备PPT大纲',generate_ppt:'生成PPT',start_job:'求职准备',start_interview:'模拟面试',read_skill_file:'读取技能资料',run_script:'执行技能脚本',save_skill:'保存新技能'};
Object.assign(labels,{update_memory:'修改记忆',delete_memory:'删除记忆',update_todo:'修改待办',complete_todo:'完成待办',delete_todo:'删除待办',read_attachment:'读取附件',list_resumes:'查询简历'});
Object.assign(labels,{web_search:'搜索互联网',read_webpage:'读取网页',list_files:'查找文件',search_files:'检索文件内容',read_file:'读取文本',write_file:'写入文件',edit_file:'修改文件',copy_file:'复制文件',move_file:'移动文件',make_directory:'创建目录',parse_document:'解析文档',run_python:'执行 Python',run_powershell:'执行 PowerShell',date_calculate:'计算日期'});
const phases={planning:'规划下一步',acting:'执行工具',observing:'观察结果',waiting_approval:'等待确认',waiting_input:'等待补充',completed:'已完成'};
labels.remember_fact='自主保存长期记忆';
let selected=null,timer=null,ready=false,skill='',skills=[],sequence=0,busy=false,renderedStatus='';
let canEditTodos=false,pendingTodo=null;
const liveTasks=new Set(),replies=new Set();
let appendReply=null;
const upgrade='当前后台尚未加载 ReAct 功能，请重启后台并刷新，再检查设置中的模型是否支持工具调用。';

async function api(path,body){
 const r=await fetch('/api/conversation-agent'+path,body===undefined?{}:{method:'POST',headers:{'content-type':'application/json'},body:JSON.stringify(body)});
 const j=await r.json();if(!r.ok)throw new Error(r.status===404&&j.detail==='Not Found'?upgrade:typeof j.detail==='string'?j.detail:'请求失败，请检查输入');return j;
}

function links(result){
 if(!result||typeof result!=='object')return '';
 if(Array.isArray(result))return result.map(links).join('');
 const download=typeof result.download==='string'&&result.download.startsWith('/api/')?`<a class="sb-btn" href="${esc(result.download)}" download>下载成品</a>`:'';
 const view=result.view&&['resume','ppt','agent','interview','aihot','todos'].includes(result.view)?`<button class="sb-btn" data-agent-view="${esc(result.view)}" data-id="${esc(result.resume_id||result.job_task_id||result.interview_task_id||'')}">${result.view==='resume'?'打开已保存简历 · 编辑岗位版本':result.view==='aihot'?'查看AI热点':result.view==='todos'?'查看已创建待办':'打开对应功能'}</button>`:'';
 const attachments=Array.isArray(result.attachments)?result.attachments.map(a=>typeof a.file_id==='string'?`<a class="sb-btn" href="/api/attachments/${encodeURIComponent(a.file_id)}" download>${esc(a.filename)}</a>`:'').join(''):'';
 return download+view+attachments+(Array.isArray(result.outputs)?result.outputs.map(o=>typeof o.download==='string'&&o.download.startsWith('/api/')?`<a class="sb-btn" href="${esc(o.download)}" download>${esc(o.name)}</a>`:'').join(''):'');
}

function todoPreview(args,editable=false){
 const items=Array.isArray(args.items)?args.items:[args];
 return items.map((item,index)=>`<article class="agent-point agent-todo-draft" data-todo-index="${index}">${editable?`<label>待办标题<input data-todo-field="title" maxlength="180" value="${esc(item.title)}"></label><label>详细要求<textarea data-todo-field="notes" rows="4" maxlength="2000">${esc(item.notes||'')}</textarea></label><label>截止日期（可留空）<input data-todo-field="due_at" value="${esc(item.due_at||'')}" placeholder="YYYY-MM-DD 或 YYYY-MM-DDTHH:MM"></label><label>优先级<select data-todo-field="priority">${[['normal','普通'],['high','高'],['low','低']].map(([v,t])=>`<option value="${v}" ${item.priority===v?'selected':''}>${t}</option>`).join('')}</select></label><label>重复<select data-todo-field="repeat">${[['none','不重复'],['daily','每天'],['weekly','每周'],['monthly','每月']].map(([v,t])=>`<option value="${v}" ${item.repeat===v?'selected':''}>${t}</option>`).join('')}</select></label>`:`<strong>${esc(item.title)}</strong><p style="white-space:pre-wrap">${esc(item.notes||'')}</p><small>${item.due_at?'截止：'+esc(item.due_at):'未设具体截止日期'} · ${item.repeat&&item.repeat!=='none'?'周期重复':'不重复'}</small>`}</article>`).join('');
}

function newsPreview(result){
 return `<section class="agent-notice"><strong>${esc(result.title)}</strong><p>来源：AIHOT · 获取时间：${esc(result.fetched_at?new Date(result.fetched_at).toLocaleString('zh-CN'):result.queried_at||'')}</p>${(result.items||[]).map(item=>{
  const url=[item.url,item.original,item.story].find(value=>typeof value==='string'&&/^https:\/\//.test(value));
  return `<article class="agent-point"><strong>${url?`<a href="${esc(url)}" target="_blank" rel="noopener noreferrer">${esc(item.title)}</a>`:esc(item.title)}</strong><small>${esc([item.source,item.time].filter(Boolean).join(' · '))}</small><p>${esc(item.summary||item.reason||'')}</p></article>`;
 }).join('')||'<p>本次没有匹配资讯，可换关键词查询。</p>'}${links(result)}</section>`;
}

function draftPreview(draft){
 if(draft.kind==='resume_selection')return roleReview(draft.plan);
 if(draft.kind==='ppt')return `<h3>${esc(draft.outline.title||'PPT大纲')}</h3>`+(draft.outline.slides||[]).map((s,i)=>`<article class="agent-point"><strong>${i+1}. ${esc(s.title)}</strong><p>${esc(s.core||s.need||'')}</p></article>`).join('');
 const state=draft.state,info=state.personalInfo||{};
 let html=`<h3>${esc(info.name||'简历草稿')} · ${esc(info.applicationPosition||draft.name)}</h3>`;
 for(const [key,label] of [['education','教育'],['workExperience','工作经历'],['skills','技能'],['projects','项目'],['honors','荣誉']]){
  const items=Array.isArray(state[key])?state[key]:[];
  if(!items.length)continue;
  html+=`<h4>${label}</h4>`+items.map(item=>`<article class="agent-point"><strong>${esc(item.projectName||item.company||item.school||item.skillName||item.honorName||'')}</strong><p>${esc([item.position,item.role,item.description].filter(v=>typeof v==='string'&&v).join('\n'))}</p>${Array.isArray(item.blocks)?item.blocks.map(b=>`<p>${esc(b.label||b.key||'')}：${esc(b.text||'')}</p>`).join(''):''}</article>`).join('');
 }
 if(state.pendingProjects?.length)html+=`<p>还有 ${state.pendingProjects.length} 个项目需要补充真实事实，可保存后到简历工作台完善。</p>`;
 for(const section of state.customSections||[])html+=`<h4>${esc(section.title)}</h4>`+(section.items||[]).map(item=>`<article class="agent-point"><strong>${esc(item.title)}</strong><p>${esc(item.description)}</p></article>`).join('');
 return html;
}

function approvalArguments(pending){
 const args={...pending.arguments};delete args._expected;
 if(pending.tool==='run_python')delete args.code;
 if(pending.tool==='run_powershell')delete args.command;
 return JSON.stringify(args,null,2);
}

function render(task){
 const box=$('chat-agent-task'),pending=task.status==='waiting_approval'?task.pending:null;
 renderedStatus=task.status;
 pendingTodo=pending&&canEditTodos&&['create_todo','create_todos'].includes(pending.tool)?{id:task.id,tool:pending.tool,args:JSON.parse(JSON.stringify(pending.arguments))}:null;
 const resumable=['waiting_input','failed','paused','interrupted'].includes(task.status);
 box.hidden=false;
 box.innerHTML=`<div class="agent-section-heading"><strong>ReAct 助手 · ${esc(states[task.status]||task.status)}</strong><a class="sb-btn" href="/api/conversation-agent/tasks/${encodeURIComponent(task.id)}/download" download>下载执行记录</a></div>
 <section class="agent-notice" aria-label="当前执行进度"><strong>${esc(phases[task.phase]||states[task.status])} · 第 ${Number(task.calls||0)} 轮</strong><p>${esc([...task.events].reverse().find(e=>e.tool==='plan')?.message||'根据你的要求选择下一步行动')}</p>${task.observations.length?`<p>最近观察：${esc(labels[task.observations.at(-1).tool]||task.observations.at(-1).tool)} · ${task.observations.at(-1).result?.error?esc(task.observations.at(-1).result.error):'已取得结果'}</p>`:''}</section>
 <p class="agent-caption">${esc(task.input.text)}${task.input.skill?` · Skill：${esc(task.input.skill)}`:''} · ${task.input.permission==='full'?'完全访问':'需要批准'}</p>
 ${task.safety?`<p class="agent-caption">本次预算：${Number(task.safety.steps)} / ${Number(task.safety.max_steps)} 步 · 累计运行 ${Math.round(task.safety.elapsed_seconds||0)} / ${Number(task.safety.timeout_seconds)} 秒 · 完成即停止</p>`:''}
 ${task.error?`<p class="agent-notice">${esc(task.error)}</p>`:''}
 ${task.reply&&!replies.has(task.id)?`<div class="agent-reply">${mdToHtml(task.reply)}</div>`:''}
 ${task.observations.filter(o=>o.tool==='query_ai_news'&&o.result?.items).map(o=>newsPreview(o.result)).join('')}
 ${task.observations.filter(o=>o.tool==='remember_fact'&&o.result?.memory_id&&!o.result.deduplicated).map(o=>`<section class="agent-notice"><strong>已记住：${esc(o.result.title)}</strong><p>${o.result.merged?'已补充到同主题记忆':'已写入长期记忆'} · ${Math.round(o.result.confidence*100)}% 来源支持度${o.result.conflict_pending?' · 有不同说法待核对':''}</p><button class="sb-btn" data-memory-graph="${esc(o.result.memory_id)}">查看记忆与来源</button></section>`).join('')}
 ${task.observations.filter(o=>o.tool==='create_todos'&&o.result?.todo_ids).map(o=>`<section class="agent-notice"><strong>已创建 ${o.result.todo_ids.length} 项待办</strong>${todoPreview(o.result)}${links(o.result)}</section>`).join('')}
 ${task.observations.filter(o=>o.tool==='commit_resume'&&o.result?.resume_id).map(o=>`<section class="agent-notice"><p>独立岗位版本已保存到当前账号的 AI 简历，可继续调整板块与内容。</p>${links(o.result)}</section>`).join('')}
 ${task.tool_progress?`<p class="agent-notice">${esc(task.tool_progress.message)} · ${Number(task.tool_progress.pct||0)}%</p>`:''}
 ${pending?`<section class="agent-answer"><h3>确认${esc(labels[pending.tool]||pending.tool)}</h3><p>${esc(pending.reason)}</p>${pending.target?`<p>当前内容：${esc(pending.target.title||pending.target.text||'')}</p>`:''}${['create_todo','create_todos'].includes(pending.tool)?`<p>核对下面的待办；没有具体日期的阶段要求保留在详细要求中。</p>${pending.arguments.attach_current_files?`<p>本次附件将关联到这些待办：${esc(task.input.attachments?.map(a=>a.filename).join('、')||'未附文件')}</p>`:''}${todoPreview(pending.arguments,canEditTodos)}`:`<pre>${esc(approvalArguments(pending))}</pre>`}
 ${pending.preview?`<div class="agent-change-preview"><strong>${esc(pending.preview.path)}${pending.preview.destination?` → ${esc(pending.preview.destination)}`:''}</strong>${pending.preview.diff!==undefined?`<pre>${esc(pending.preview.diff||'内容没有变化')}</pre>${pending.preview.diff_truncated?'<p>差异较长，完整待写内容见上方参数。</p>':''}`:''}<p>执行前会核对文件是否变化；变化后需要重新确认。</p></div>`:''}
 ${['run_python','run_powershell'].includes(pending.tool)?`<p>本次工作目录：${esc(pending.arguments.cwd||'任务输出目录')} · 单次上限 ${Number(pending.arguments.timeout)} 秒</p><pre>${esc(pending.arguments.code||pending.arguments.command)}</pre><p>代码使用当前系统用户权限，可联网及访问授权目录之外的文件；请核对完整内容后确认本次执行。</p>`:''}
 ${pending.tool==='run_script'?`<p>脚本使用当前系统用户权限，可联网、安装依赖及访问项目之外的文件；此确认只针对本次脚本和参数。</p><p>任务技能版本：${esc(task.skill_info?.revision?.slice(0,12)||'')} <a class="sb-btn" href="/api/conversation-agent/tasks/${encodeURIComponent(task.id)}/skill-file?path=${encodeURIComponent(pending.arguments.path)}" download>查看本次脚本</a></p>`:''}
 ${task.draft?`${draftPreview(task.draft)}${task.draft.kind==='resume_selection'?'':`<details class="agent-sources"><summary>展开编辑草稿</summary><label>${task.draft.kind==='ppt'?'编辑大纲':'编辑简历草稿'}<textarea id="chat-agent-draft" rows="10">${esc(JSON.stringify(task.draft.kind==='ppt'?{outline:task.draft.outline}:{state:task.draft.state},null,2))}</textarea></label></details>`}`:''}
 <div class="agent-actions"><button class="sb-btn primary" data-agent-action="approve">确认并执行</button><button class="sb-btn" data-agent-action="reject">拒绝本次操作</button></div></section>`:''}
 ${resumable?`<form id="chat-agent-answer"><label>${task.question?esc(task.question):'补充要求或检查记录后继续'}<textarea name="answer" rows="3" maxlength="16000" ${task.status==='waiting_input'?'required':''}></textarea></label><button class="sb-btn" type="submit">继续任务</button></form>`:''}
 ${task.observations.map(o=>`<details class="agent-point"><summary>${esc(labels[o.tool]||o.tool)} · 查看结果</summary><pre>${esc(JSON.stringify(o.result,null,2))}</pre><div class="agent-actions">${links(o.result)}</div></details>`).join('')}
 <details class="agent-events"><summary>规划 → 执行 → 观察</summary><ol>${task.events.slice(-20).map(e=>`<li><div>${esc(e.message)}${e.reason?`<small>${esc(e.reason)}</small>`:''}</div></li>`).join('')}</ol></details>`;
 box.querySelectorAll('button').forEach(b=>b.disabled=busy);
 box.querySelectorAll('[data-memory-graph]').forEach(b=>b.onclick=()=>window.openMemoryGraph?.(b.dataset.memoryGraph));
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
 if(task.status==='completed'&&task.reply&&liveTasks.has(id)&&!replies.has(id)){
  replies.add(id);appendReply?.('assistant',task.reply);
  window.dispatchEvent(new Event('todo-changed'));
  window.dispatchEvent(new CustomEvent('memory-consolidated',{detail:{}}));
 }
 if(force||task.status!==renderedStatus||!$('chat-agent-answer')&&!$('chat-agent-draft')&&!$('chat-agent-task').querySelector('.agent-answer [data-todo-field], [data-role-review]')||task.status==='running')render(task);
 if(task.status==='running')timer=setTimeout(()=>detail().catch(e=>toast(e.message,'err')),1400);else await history();
}

async function action(name,payload={}){
 if(busy||!selected)return;
 busy=true;$('chat-agent-task').querySelectorAll('button').forEach(b=>b.disabled=true);
 try{
  if(name==='approve'||name==='reject'){
   payload={approve:name==='approve'};
   if(name==='approve'&&pendingTodo?.id===selected){
    const args=JSON.parse(JSON.stringify(pendingTodo.args));
    const entries=Array.isArray(args.items)?args.items:[args];
    $('chat-agent-task').querySelectorAll('.agent-answer [data-todo-index]').forEach(row=>{
     const item=entries[Number(row.dataset.todoIndex)];
     row.querySelectorAll('[data-todo-field]').forEach(input=>{item[input.dataset.todoField]=input.dataset.todoField==='due_at'?(input.value.trim()||null):input.value;});
    });
    payload.arguments=args;
   }
   if(name==='approve'&&$('chat-agent-draft'))payload.draft=JSON.parse($('chat-agent-draft').value);
   if(name==='approve'&&$('chat-agent-task').querySelector('[data-role-review]'))payload.draft=roleSelection($('chat-agent-task'));
   name='approve';
  }
  await api(`/tasks/${encodeURIComponent(selected)}/${name}`,payload);await detail(true);
  window.dispatchEvent(new Event('todo-changed'));
  window.dispatchEvent(new CustomEvent('memory-consolidated',{detail:{}}));
 }catch(e){toast(e instanceof SyntaxError?'草稿JSON格式无效，请检查后再确认':e.message,'err');}
 finally{busy=false;$('chat-agent-task').querySelectorAll('button').forEach(b=>b.disabled=false);}
}

async function loadSkills(){
 const response=await fetch('/api/skills');if(!response.ok)throw new Error(upgrade);
 skills=(await response.json()).skills;
 if(skill&&!skills.some(s=>s.name===skill&&s.enabled)){skill='';$('chat-skill-selected').textContent='未选择 Skill';}
}

async function showTools(){
 const data=await api('/tools');
 $('chat-tool-project').value=data.directories.project_directory;
 $('chat-tool-roots').value=data.directories.allowed_directories.join('\n');
 $('chat-tool-saved').textContent='';
 $('chat-tool-catalog').innerHTML=`<h3>可调用工具 · ${data.tools.length} 项</h3>`+data.tools.map(tool=>`<details class="agent-point"><summary><strong>${esc(labels[tool.name]||tool.name)}</strong> · ${esc(data.permission_levels[tool.permission])}</summary><p>${esc(tool.description)}</p><small>${esc(tool.name)}</small><pre>${esc(JSON.stringify(tool.parameters,null,2))}</pre></details>`).join('');
 $('chat-tool-dialog').showModal();
}

function picker(input){
 const box=$('chat-skill-picker');const match=input.value.match(/^\/([\w-]*)\s*$/);
 if(!match){box.hidden=true;return;}
 const filtered=skills.filter(s=>s.name.toLowerCase().includes(match[1].toLowerCase()));
 box.hidden=false;
 box.innerHTML=filtered.map(s=>`<button type="button" data-skill="${esc(s.name)}" ${s.enabled?'':'disabled'}><strong>/${esc(s.name)}</strong><span>${esc(s.description)}${s.enabled?'':' · 已停用'}</span></button>`).join('')||'<p>还没有匹配的 Skill，请在「Skill 管理」中创建或导入。</p>';
}

export function initConversationAgent({input,button,appendMsg}){
 appendReply=appendMsg;
 const toggle=$('chat-agent-mode');
 const hint=()=>{$('chat-mode-hint').textContent=ready?'自主规划 · 执行工具 · 观察结果 · 记忆可追溯':'正在检查 ReAct 后台能力';};
 toggle.addEventListener('change',hint);
 async function initialize(){
  try{const previous=canEditTodos;const capabilities=await api('/capabilities');if(capabilities.strategy!=='react')throw new Error(upgrade);canEditTodos=Boolean(capabilities.version>=2&&capabilities.tools?.includes('create_todos'));$('chat-tools-upgrade').hidden=canEditTodos&&capabilities.tools?.includes('query_ai_news');ready=true;toggle.disabled=true;toggle.checked=true;$('chat-agent-unavailable').hidden=true;await loadSkills();const tasks=await history();if(!selected&&tasks.length)selected=tasks[0].id;await detail(previous!==canEditTodos);}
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
 $('chat-agent-tools').addEventListener('click',()=>showTools().catch(e=>toast(e.message,'err')));
 $('chat-tool-close').addEventListener('click',()=>$('chat-tool-dialog').close());
 $('chat-tool-directories').addEventListener('submit',async e=>{
  e.preventDefault();const button=e.currentTarget.querySelector('button');button.disabled=true;
  try{const data=await api('/tool-directories',{allowed_directories:$('chat-tool-roots').value.split('\n').map(s=>s.trim()).filter(Boolean)});$('chat-tool-roots').value=data.allowed_directories.join('\n');$('chat-tool-saved').textContent='目录授权已保存，下次工具调用生效';}
  catch(error){toast(error.message,'err');}finally{button.disabled=false;}
 });
 $('chat-agent-task').addEventListener('click',e=>{
  const view=e.target.closest('[data-agent-view]');if(view){window.dispatchEvent(new CustomEvent('open-agent-tool',{detail:{view:view.dataset.agentView,id:view.dataset.id}}));return;}
  const b=e.target.closest('[data-agent-action]');if(b)action(b.dataset.agentAction);
 });
 return {
  enabled:()=>true,
  async reset(){
   if(ready){const rows=await api('/tasks');if(rows.tasks.some(t=>t.status==='running')){toast('助手仍在执行，请等待完成后再开始新对话','warn');return false;}}
   clearTimeout(timer);sequence++;selected=null;skill='';$('chat-agent-task').hidden=true;$('chat-agent-history').value='';$('chat-skill-picker').hidden=true;$('chat-skill-selected').textContent='未选择 Skill';return true;
  },
  async send(text,attachments){
   if(busy)return false;
   if(!ready){toast('ReAct 后台尚未就绪，请点击「检查后台」；模型需在设置中支持工具调用','warn');return false;}
   busy=true;button.disabled=input.disabled=true;
   appendMsg('user',text,false,attachments);
   try{
    const current=selected?await api('/tasks/'+encodeURIComponent(selected)):null;
    let task;
    if(current&&['waiting_input','failed','paused','interrupted'].includes(current.status)&&!attachments.length){
     task=await api(`/tasks/${encodeURIComponent(selected)}/continue`,{answer:text});
    }else{
     if(current&&['running','waiting_approval'].includes(current.status))throw new Error(current.status==='waiting_approval'?'请先确认或拒绝当前操作':'当前任务仍在执行');
     task=await api('/tasks',{text,attachments,skill,permission:'approval'});
    }
    liveTasks.add(task.id);selected=task.id;await detail(true);await history();return true;
   }catch(e){appendMsg('assistant','任务未能启动：'+e.message);return false;}
   finally{busy=false;button.disabled=input.disabled=false;$('chat-agent-task').querySelectorAll('button').forEach(b=>b.disabled=false);}
  },
 };
}
