// AI 简历视图：懒加载 Vue 子应用（/resume/，构建产物由 FastAPI 托管）。
// iframe 只在第一次切到该视图时赋 src，避免拖慢首屏。

let frame = null;
let loaded = false;
let ready = false;
let pending = null;
let sequence = 0;

function sendPending() {
  if (!ready || !pending) return;
  frame.contentWindow.postMessage(pending, location.origin);
  pending = null;
}

export function initResumeView() {
  frame = document.getElementById('resume-frame');
  window.addEventListener('message', event => {
    if (event.origin !== location.origin || event.source !== frame?.contentWindow) return;
    if (event.data?.type === 'pm:resume-ready') {
      ready = true;
      sendPending();
    }
    if (event.data?.type === 'pm:resume-result' && event.data.error) {
      import('./ui.js').then(({ toast }) => toast(event.data.error, 'err'));
    }
  });
}

export function loadResumeView(id = '', jobId = '', jd = '') {
  if (!frame) return;
  pending = { type: 'pm:resume-open', id, jobId, jd, requestId: ++sequence };
  if (!loaded) {
    frame.src = frame.dataset.src || '/resume/';
    loaded = true;
  }
  sendPending();
}
