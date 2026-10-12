import { esc } from './ui.js';

const statuses={main:'优先采用',support:'补充展示',exclude:'建议排除'};
const sections={education:'教育背景',projects:'项目经历',workExperience:'工作经历',skills:'相关技能',honors:'相关荣誉','custom:student':'学生工作与组织经历','custom:lab':'实验室管理经历','custom:technical':'相关技术能力','custom:other':'其他相关经历'};
function sourceLink(source){
 let url='';try{const parsed=new URL(source.url);if(parsed.protocol==='https:'&&!parsed.username&&!parsed.password)url=parsed.href;}catch{}
 return `<p>${url?`<a href="${esc(url)}" target="_blank" rel="noopener noreferrer">${esc(source.title)}</a>`:esc(source.title)} · ${source.page_fetched?'网页正文摘录':'搜索摘要'} · ${esc(source.fetched_at||'')}</p>`;
}
export function roleReview(plan){
 return `<section data-role-review><h3>${esc(plan.title)} · 素材取舍</h3><p>${esc(plan.summary)}</p>
 ${plan.research?`<p class="agent-notice">网络资料可能属于类似岗位或过往招聘，请核对是否适用于本次申请。</p><details><summary>查看调查内容与来源</summary><pre>${esc(plan.jd)}</pre>${plan.sources.map(sourceLink).join('')}</details><label><input type="checkbox" data-role-research>我已核对来源并确认采用这些岗位要求</label>`:''}
 ${plan.gaps?.length?`<div class="agent-notice"><strong>需要补充的真实材料</strong>${plan.gaps.map(g=>`<p>${esc(g)}</p>`).join('')}</div>`:''}
 ${plan.candidates.map(item=>`<article class="agent-point"><label><input type="checkbox" data-role-material="${esc(item.id)}" ${item.status!=='exclude'?'checked':''}><strong>${esc(item.title)}</strong> · ${esc(statuses[item.status])} · ${esc(sections[item.section]||item.section)}</label><p>${esc(item.reason)}</p>${item.quote?`<blockquote>${esc(item.quote)}</blockquote>`:''}<details><summary>核对原始素材</summary><pre>${esc(item.text)}</pre></details></article>`).join('')}
 <p>可以取消建议采用项或重新勾选排除项；没有相关经历时保留缺口，基础信息仍可生成。</p></section>`;
}
export function roleSelection(root){
 const review=root.querySelector('[data-role-review]');
 return {selected_ids:[...review.querySelectorAll('[data-role-material]:checked')].map(el=>el.dataset.roleMaterial),confirmed_research:review.querySelector('[data-role-research]')?.checked||false};
}
export function showRoleReview(plan){
 return new Promise(resolve=>{
  const dialog=document.createElement('dialog');dialog.className='resume-role-dialog';
  dialog.innerHTML=`${roleReview(plan)}<div class="agent-actions"><button class="sb-btn primary" data-confirm>确认取舍并生成独立版本</button><button class="sb-btn" data-dismiss>取消</button></div><p data-error class="agent-notice" hidden></p>`;
  const finish=value=>{dialog.close();dialog.remove();resolve(value);};
  dialog.querySelector('[data-dismiss]').onclick=()=>finish(null);
  dialog.addEventListener('cancel',event=>{event.preventDefault();finish(null);});
  dialog.querySelector('[data-confirm]').onclick=()=>{const selection=roleSelection(dialog);if(plan.research&&!selection.confirmed_research){const error=dialog.querySelector('[data-error]');error.hidden=false;error.textContent='请先核对调查来源与岗位要求';return;}finish(selection);};
  document.body.append(dialog);dialog.showModal();
 });
}
