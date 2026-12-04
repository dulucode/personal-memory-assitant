import {esc} from './ui.js';

export function taskChecklist(task) {
  const plan=task.acceptance?.plan;
  if(!plan?.items?.length)return '';
  const labels={completed:'已核对',pending:'待完成',cancelled:'用户已取消'};
  return `<section class="agent-sources task-checklist" aria-label="任务清单"><strong>任务清单 · ${Number(plan.completed)} 项已核对 / ${plan.items.length-Number(plan.cancelled||0)} 项有效要求</strong><ol>${plan.items.map(r=>`<li><span>${esc(labels[r.status]||'待核对')}</span> · ${esc(r.user_quote)}${r.count>1?` <small>（已取得 ${r.matched_ids?.length||0}/${Number(r.count)} 项结果）</small>`:''}</li>`).join('')}</ol><small>按实际读取、保存及交付记录核对；内容正确性见原文依据。</small></section>`;
}

export function completionLabel(task, fallback='已完成') {
  if(task.status!=='completed'||!task.acceptance)return fallback;
  return ({passed:'交付检查通过',needs_attention:'已结束 · 交付需核对',not_applicable:'已回复',not_evaluated:'已结束 · 结果待核对'})[task.acceptance.status]||fallback;
}

export function deliveryAcceptance(task) {
  const a=task.acceptance;
  if(!a||a.status==='not_applicable')return '';
  const heading=({passed:'交付检查通过',needs_attention:'交付检查待核对',not_evaluated:'结果需人工核对'})[a.status]||'交付检查';
  return `<section class="agent-sources" aria-label="交付检查"><strong>${heading}</strong><p>${Number(a.passed||0)} 项通过${a.failed?`，${Number(a.failed)} 项需核对`:''}</p><details><summary>查看检查结果</summary><ul>${(a.checks||[]).map(c=>`<li>${c.passed?'通过':'需核对'}：${esc(c.label||'交付结果')} · ${esc(c.message)}</li>`).join('')}</ul><p>检查文件版本、文档结构与实际保存状态；内容准确性和排版仍需审阅。</p></details></section>`;
}

export function executionHint(task){
 const remaining=task.acceptance?.plan?.pending||0;
 const text=task.status==='running'?`正在执行${remaining?'，清单还有'+Number(remaining)+'项待核对':''}；你可以停止任务。`:
 task.status==='waiting_input'?'需要补充信息，填写下方回答后继续；已保存的结果会保留。':
 task.status==='waiting_approval'?'请先核对待执行内容，批准或拒绝后继续。':
 ['paused','interrupted','failed'].includes(task.status)?'执行已暂停或中断；核对已有结果后，可在下方补充要求并继续。':
 task.acceptance?.outcome==='partial'?'本次仅完成部分要求，请核对清单中剩余事项。':
 ['blocked','not_found'].includes(task.acceptance?.outcome)?'本次未能完成要求，请查看原因并补充资料。':'';
 return text?`<p class="agent-caption" role="status">${esc(text)}</p>`:'';
}
