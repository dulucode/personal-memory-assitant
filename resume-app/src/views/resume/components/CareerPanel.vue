<template>
  <details class="career-settings">
    <summary><span>⚙ 投递方向与页数</span><small>{{ store.career.direction === 'ai-app' ? 'AI 应用开发' : '算法工程' }} · {{ store.career.pageMode === 'single' ? '单页精选' : '多页模式' }}</small></summary>
  <section class="career-panel">
    <div class="career-heading"><b>投递方向</b><a-button type="link" size="small" :loading="saving" @click="saveVariant">另存另一方向</a-button></div>
    <a-radio-group v-model:value="store.career.direction" button-style="solid"><a-radio-button value="ai-app">AI 应用开发</a-radio-button><a-radio-button value="algorithm">算法工程</a-radio-button></a-radio-group>
    <div class="page-mode"><b>简历页数</b><a-radio-group v-model:value="store.career.pageMode" aria-label="简历页数模式"><a-radio-button value="multi">多页模式</a-radio-button><a-radio-button value="single">单页模式</a-radio-button></a-radio-group></div>
    <div v-if="store.career.pageMode === 'single' || store.resumeSetting.currentTemplate === 'pro-reference'" class="single-appearance">
      <b>强调色与照片</b>
      <div class="accent-options"><button v-for="color in colors" :key="color.value" type="button" :style="{ '--swatch': color.value }" :aria-pressed="accent === color.value" @click="store.resumeSetting.singleAccent = color.value">{{ color.name }}</button><label>自选颜色 <input type="color" aria-label="单页强调色" :value="accent" @input="setAccent" /></label></div>
      <a-checkbox :checked="store.resumeSetting.singleShowAvatar !== false" @update:checked="setAvatarVisible">显示右上角头像</a-checkbox>
      <small>头像在「个人信息」中上传；强调色用于项目名称、章节线条和页边装饰。</small>
    </div>
    <details><summary>岗位要求（可选）</summary><a-textarea v-model:value="store.career.jd" :maxlength="6000" :auto-size="{ minRows: 3, maxRows: 6 }" placeholder="粘贴岗位 JD，用于调整内容重点与项目推荐" aria-label="岗位要求" /></details>
    <div class="career-actions"><a-button :loading="loading" @click="openMaterials">选择记忆素材</a-button><a-button :loading="ranking" @click="rank">推荐项目取舍</a-button></div>
    <p class="career-help">{{ store.career.pageMode === 'single' ? '单页模式按岗位相关性与实际排版空间精选 2–4 个合格项目，保留职责、技术难题和量化成果，使用可读字号；原始内容保留。素材不足时按实际数量展示，仍超页时提示调整。' : '多页模式展示所有勾选且合格的项目，正文按正常大小分页。' }}</p>
    <p v-if="store.career.pageMode === 'single'" class="single-selection">本次精选：{{ output.projects.map(p => p.projectName).join('、') || '暂无合格项目，请补充项目细节' }}</p>
    <div v-if="recommendations.length" class="recommendations"><div v-for="item in recommendations" :key="item.id"><b>{{ item.title }}</b><small>{{ item.missing?.length ? '待补充：' + item.missing.join('；') : item.reason }}</small></div><a-button size="small" @click="applyRanking">采用排序与精选项目</a-button></div>
    <a-modal v-model:open="materialsOpen" title="选择记忆库素材" :confirm-loading="generating" ok-text="生成并追加所选素材" @ok="generateSelected">
      <p>勾选需要的经历；同名合格项目跳过，待补充项目只合并缺少的栏目，保留手工内容和锁定项。</p>
      <div v-for="group in groups" :key="group.key" class="material-group"><b>{{ group.label }}</b><label v-for="(item, i) in materialDraft?.[group.key] || []" :key="i"><a-checkbox v-model:checked="selected[`${group.key}:${i}`]">{{ item[group.field] || '未命名条目' }}</a-checkbox></label></div>
      <p v-if="!materialCount">记忆库暂无可用经历，请先在记忆库中补充。</p>
    </a-modal>
  </section>
  </details>
</template>
<script setup lang="ts">
import { computed, ref, watch } from 'vue';
import { message } from 'ant-design-vue';
import { useResumeStore } from '../../../store';
import { useResumeMeta } from '../../../store/useResumeMeta';
import { getCurrentResumeId } from '../../../store/currentResume';
import { resumeForOutput } from '../../../utils/projectStructure';
import { singleAccent } from '../../../utils/singleAppearance';
const store = useResumeStore(), meta = useResumeMeta();
const output = computed(() => resumeForOutput(store.$state));
const colors = [{ name: '深蓝', value: '#1F4E79' }, { name: '墨绿', value: '#23645A' }, { name: '石墨', value: '#46556B' }];
const accent = computed(() => singleAccent(store.resumeSetting.singleAccent));
function setAccent(event: Event) { store.resumeSetting.singleAccent = singleAccent((event.target as HTMLInputElement).value); }
function setAvatarVisible(value: boolean) { store.resumeSetting.singleShowAvatar = value; }
watch(() => [store.resumeSetting.singleAccent, store.resumeSetting.singleShowAvatar], () => store.saveToLocalStorage());
const saving = ref(false), loading = ref(false), ranking = ref(false), generating = ref(false), materialsOpen = ref(false);
const materialDraft = ref<any>(null), selected = ref<Record<string, boolean>>({}), recommendations = ref<any[]>([]);
let rankingResume = '', materialResume = '';
let rankingSnapshot = '';
const groups = [{ key: 'projects', label: '项目经历', field: 'projectName' }, { key: 'workExperience', label: '工作经历', field: 'company' }, { key: 'education', label: '教育背景', field: 'school' }, { key: 'skills', label: '技能', field: 'skillName' }, { key: 'honors', label: '荣誉', field: 'honorName' }];
const materialCount = computed(() => groups.reduce((n, g) => n + (materialDraft.value?.[g.key]?.length || 0), 0));
watch(() => store.career, () => { store.saveToLocalStorage(); recommendations.value = []; }, { deep: true });
watch(() => store.career.direction, direction => { if (['', 'AI 应用开发', '算法工程'].includes(store.personalInfo.applicationPosition)) store.updatePersonalInfo({ applicationPosition: direction === 'algorithm' ? '算法工程' : 'AI 应用开发' }); });
async function saveVariant() {
  saving.value = true;
  const snapshot = JSON.parse(JSON.stringify(store.$state));
  const direction = store.career.direction === 'ai-app' ? 'algorithm' : 'ai-app';
  snapshot.career.direction = direction;
  snapshot.personalInfo.applicationPosition = direction === 'algorithm' ? '算法工程' : 'AI 应用开发';
  try { await meta.createResume(`${meta.currentName.slice(0, 10)} · ${direction === 'algorithm' ? '算法' : 'AI开发'}`); await store.applyFetchedState(snapshot); store.saveToLocalStorage(); await store.flushSync(); message.success('已复制为独立简历，可分别打磨'); }
  catch { message.error('另存失败，请重试'); } finally { saving.value = false; }
}
async function openMaterials() {
  loading.value = true; materialResume = getCurrentResumeId();
  try { const r = await fetch(`/api/resume/memory-draft?structure=false&direction=${store.career.direction}`); if (!r.ok) throw new Error(); const j = await r.json(); if (materialResume !== getCurrentResumeId()) return; materialDraft.value = j.draft; selected.value = {}; groups.forEach(g => (j.draft[g.key] || []).forEach((_: any, i: number) => { selected.value[`${g.key}:${i}`] = true; })); materialsOpen.value = true; }
  catch { message.error('读取记忆素材失败'); } finally { loading.value = false; }
}
async function generateSelected() {
  if (materialResume !== getCurrentResumeId()) { materialsOpen.value = false; message.warning('简历已切换，请重新选择素材'); return; }
  const draft = { ...materialDraft.value };
  groups.forEach(g => { draft[g.key] = (draft[g.key] || []).filter((_: any, i: number) => selected.value[`${g.key}:${i}`]); });
  if (!groups.some(g => draft[g.key].length)) { message.info('请至少选择一项素材'); return; }
  generating.value = true;
  try { const r = await fetch('/api/resume/draft/structure', { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify({ draft, direction: store.career.direction, jd: store.career.jd }) }); const j = await r.json(); if (!r.ok) throw new Error(j.detail); if (materialResume !== getCurrentResumeId()) { message.warning('简历已切换，未追加素材'); return; } store.applyMemoryDraft(j.draft); materialsOpen.value = false; }
  catch { message.error('生成失败，所选材料已保留，可重试'); } finally { generating.value = false; }
}
async function rank() {
  ranking.value = true; rankingResume = getCurrentResumeId();
  rankingSnapshot = JSON.stringify({ projects: store.projects, career: store.career });
  try { const r = await fetch('/api/resume/project/recommend', { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify({ projects: store.projects, direction: store.career.direction, jd: store.career.jd }) }); const j = await r.json(); if (!r.ok) throw new Error(); if (rankingResume === getCurrentResumeId() && rankingSnapshot === JSON.stringify({ projects: store.projects, career: store.career })) recommendations.value = j.projects; }
  catch { message.error('推荐失败，请重试'); } finally { ranking.value = false; }
}
function applyRanking() { if (rankingResume !== getCurrentResumeId() || rankingSnapshot !== JSON.stringify({ projects: store.projects, career: store.career })) { recommendations.value = []; message.info('内容已变化，请重新推荐'); return; } const scores = new Map(recommendations.value.map((r, i) => [r.id, i])); store.projects.sort((a, b) => (scores.get(a.id) ?? 999) - (scores.get(b.id) ?? 999)); store.projects.forEach(p => { p.included = recommendations.value.some(r => r.id === p.id && r.selected); }); store.saveToLocalStorage(); message.success('已采用推荐，可随时调整项目顺序与勾选'); }
</script>
<style scoped>
.career-settings { margin: 0 0 10px; border: 1px solid #eee2d0; border-radius: 8px; background: #fffdf7; }
.career-settings > summary { display: flex; align-items: center; justify-content: space-between; gap: 8px; cursor: pointer; padding: 10px 12px; font-size: 14px; font-weight: 600; list-style: none; }
.career-settings > summary::after { content: '⌄'; color: #99846a; }
.career-settings[open] > summary::after { content: '⌃'; }
.career-settings > summary small { margin-left: auto; font-size: 12px; color: #8c7862; font-weight: 400; }
.career-settings .career-panel { margin: 0; border: 0; background: transparent; padding: 12px; }
.career-panel { background:#fff; border:1px solid #e8e5de; border-radius:12px; margin:4px 8px 14px; padding:16px; font-family:'Microsoft YaHei',Arial,sans-serif; }
.career-heading { display:flex; justify-content:space-between; align-items:center; margin-bottom:10px; }
.page-mode { display:flex; align-items:center; gap:12px; margin-top:15px; font-size:12px; }
.single-appearance { margin-top:15px; padding:12px; background:#f5f7fa; border-radius:8px; font-size:12px; }
.accent-options { display:flex; align-items:center; flex-wrap:wrap; gap:8px; margin:10px 0; }
.accent-options button { border:1px solid #d8dfe8; background:white; border-radius:6px; padding:5px 9px; color:var(--swatch); cursor:pointer; }
.accent-options button[aria-pressed="true"] { border-color:var(--swatch); box-shadow:0 0 0 1px var(--swatch); }
.accent-options input { width:30px; height:25px; vertical-align:middle; padding:0; border:0; cursor:pointer; }
.single-appearance small { display:block; margin-top:8px; color:#777; line-height:1.7; }
.single-selection { margin:8px 0 0; color:#555; font-size:12px; line-height:1.7; }
.career-panel details { margin-top:13px; font-size:12px; color:#777; }
.career-panel summary { cursor:pointer; margin-bottom:8px; }
.career-actions { display:flex; gap:8px; margin-top:14px; }
.career-help { font-size:11px; color:#888; margin:10px 0 0; line-height:1.7; }
.recommendations { margin-top:12px; font-size:12px; }
.recommendations small { display:block; color:#777; margin:4px 0 8px; }
.material-group { margin-top:15px; }
.material-group label { display:block; margin-top:8px; }
</style>
