// AI 简历视图：懒加载 Vue 子应用（/resume/，构建产物由 FastAPI 托管）。
// iframe 只在第一次切到该视图时赋 src，避免拖慢首屏。

let frame = null;
let loaded = false;

export function initResumeView() {
  frame = document.getElementById('resume-frame');
}

export function loadResumeView() {
  if (!frame || loaded) return;
  frame.src = frame.dataset.src || '/resume/';
  loaded = true;
}
