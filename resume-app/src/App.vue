<script setup lang="ts">
import Header from "./components/Header/index.vue";
import ThemeSwitcher from './components/ThemeSwitcher/index.vue';
import NarrowScreen from './components/narrow/index.vue';
import { useResumeStore } from './store/useResumeStore';
import { useResumeMeta } from './store/useResumeMeta';
import { useSettingsStore } from './store/useSettingsStore';
import { onMounted, ref, onBeforeMount, onBeforeUnmount } from 'vue';
import { useRoute } from 'vue-router';
const route = useRoute();
const settingsStore = useSettingsStore();
const showNarrowScreen = ref(false);


// 检查屏幕宽度
const checkScreenWidth = () => {
  showNarrowScreen.value = window.innerWidth < 768;
};

onBeforeMount(() => {
  checkScreenWidth();
  window.addEventListener('resize', checkScreenWidth);
});
onBeforeUnmount(() => window.removeEventListener('resize', checkScreenWidth));

// 页面加载时初始化
onMounted(async () => {
  const resumeStore = useResumeStore();
  const resumeMeta = useResumeMeta();
  // 多简历启动：定位当前简历并装载数据（后端自动迁移旧单文件），再处理首访示例数据
  try {
    await resumeMeta.boot();
  } finally {
    resumeStore.markHydrated();
  }
  (window as any).pmFlushAccount = () => resumeStore.flushSync();
  // New local accounts start with an empty resume; sample fill remains explicit.
  settingsStore.initTheme();
});
</script>

<template>
  <narrow-screen v-if="showNarrowScreen && route.path !== '/'" />
  <template v-else>
    <Header />
    <a-config-provider :theme="{
      token: {
        colorPrimary: settingsStore.theme,
      },
    }">
      <router-view v-slot="{ Component }">
        <keep-alive include="aiDeep">
          <component :is="Component" />
        </keep-alive>
      </router-view>
    </a-config-provider>
    <ThemeSwitcher />
  </template>
</template>


<style scoped>
.logo {
  height: 6em;
  padding: 1.5em;
  will-change: filter;
  transition: filter 300ms;
}

.logo:hover {
  filter: drop-shadow(0 0 2em #646cffaa);
}

.logo.vue:hover {
  filter: drop-shadow(0 0 2em #42b883aa);
}
</style>
