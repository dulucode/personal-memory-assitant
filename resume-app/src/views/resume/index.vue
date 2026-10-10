<!-- 父组件代码 -->
<template>
  <div class="resume resume-workbench">

    <!-- 左侧简历内容编辑组件 -->
    <div class="left">
      <div class="btn-group">
        <!-- 预览填充 -->
        <a-popconfirm title="填充会覆盖当前数据，确定吗？" ok-text="确定" cancel-text="取消" @confirm="resumeStore.autoFillData">
          <template #icon><question-circle-outlined style="color: red" /></template>
          <a-button type="primary" ghost>
            <eye-outlined />
            预览填充
          </a-button>
        </a-popconfirm>

        <!-- 清空数据 -->
        <a-popconfirm title="确定要清空当前简历数据吗？" ok-text="清空" cancel-text="取消" @confirm="resumeStore.clearData">
          <template #icon><warning-outlined style="color: red" /></template>
          <a-button danger>
            <delete-outlined />
            清空数据
          </a-button>
        </a-popconfirm>

        <!-- 导出数据 -->
        <a-button type="default" @click="resumeStore.exportData">
          <download-outlined />
          导出JSON
        </a-button>

        <!-- 导入按钮 -->
        <a-upload v-model:fileList="fileList" :beforeUpload="handleFileUpload" :showUploadList="false"
          accept="application/json">
          <a-button type="dashed">
            <upload-outlined />
            导入JSON
          </a-button>
        </a-upload>
      </div>

      <resumeEdit />
      <!-- 底部致谢：界面展示已移除，来源致谢保留在此注释与本仓库 README —— 项目基于开源项目 AIResume（github.com/weidong-repo/AIResume）改造 -->
    </div>
    <!-- 右侧简历展示组件 -->
    <div class="right">
      <resumePreview />
    </div>
  </div>
</template>

<script setup lang="ts">
import resumeEdit from './components/resumeEdit.vue';
import resumePreview from './components/resumePreview.vue';
import { useResumeStore } from "../../store/useResumeStore";
import { UploadOutlined } from '@ant-design/icons-vue';
import { message } from "ant-design-vue";
import type { UploadProps } from "ant-design-vue";
import { ref } from 'vue';
const resumeStore = useResumeStore();
const fileList = ref<UploadProps["fileList"]>([]);

// 处理文件上传
const handleFileUpload = (file: File) => {
  if (file.type !== "application/json") {
    message.error("请上传 JSON 文件！");
    return false;
  }
  resumeStore.importData(file);
  // 清空 fileList，避免重复上传不触发事件
  fileList.value = [];
  return false;
};
</script>

<style scoped>
.resume {
  display: grid;
  grid-template-columns: minmax(0, 48%) minmax(0, 52%);
  grid-template-rows: minmax(0, 1fr);
  flex: 1;
  min-height: 0;
  overflow: hidden;
  background: #fffdf9;
}

.left {
  min-width: 0;
  height: 100%;
  background-color: var(--bg-color);
  transition: all 0.3s;
  font-family: 'Microsoft YaHei', Arial, sans-serif;
  display: flex;
  flex-direction: column;
  /* 改为纵向布局 */
}

.right {
  min-width: 0;
  min-height: 0;
  height: 100%;
  position: relative;
  overflow: hidden;
  border-left: 1px solid #f0e5d7;
}

.btn-group {
  min-height: 50px;
  padding: 8px 14px;
  display: flex;
  justify-content: flex-start;
  flex-wrap: wrap;
  gap: 8px;
  align-items: center;
  background-color: var(--bg-color);
  flex-shrink: 0;
  border-bottom: 1px solid #f1e8dc;
  /* 防止按钮组被压缩 */
}

/* 让编辑区域占满剩余空间并添加滚动 */
:deep(.resume-edit) {
  flex: 1;
  min-height: 0;
  overflow-y: auto;
}
@media (max-width: 960px) {
  .resume { display: flex; flex-direction: column; overflow-y: auto; }
  .left { flex: none; height: 620px; }
  .right { flex: none; height: 100%; border-left: 0; border-top: 1px solid #f0e5d7; }
}
@media (max-width: 540px) {
  .btn-group { padding: 8px; gap: 6px; }
  .left { height: 580px; }
}
</style>
