import { createRouter, createWebHistory } from 'vue-router'

import AiView from '../views/AiView.vue'
import ComingSoonView from '../views/ComingSoonView.vue'
import EnvView from '../views/EnvView.vue'
import HistoryView from '../views/HistoryView.vue'
import PortsView from '../views/PortsView.vue'
import StyleGuideView from '../views/StyleGuideView.vue'

const router = createRouter({
  history: createWebHistory(import.meta.env.BASE_URL),
  routes: [
    {
      path: '/',
      redirect: '/ai',
    },
    {
      path: '/ai',
      name: 'ai',
      component: AiView,
    },
    {
      path: '/history',
      name: 'history',
      component: HistoryView,
    },
    {
      path: '/env',
      name: 'env',
      component: EnvView,
    },
    {
      path: '/ports',
      name: 'ports',
      component: PortsView,
    },
    {
      path: '/packages',
      name: 'packages',
      component: ComingSoonView,
      props: { title: '全局包', description: '查看全局安装的命令行工具与版本。' },
    },
    {
      path: '/tool-config',
      name: 'tool-config',
      component: ComingSoonView,
      props: { title: '工具配置', description: '集中查看与编辑各工具的配置文件。' },
    },
    {
      path: '/styleguide',
      name: 'styleguide',
      component: StyleGuideView,
    },
    {
      path: '/config',
      redirect: '/ai',
    },
    {
      path: '/providers',
      redirect: '/ai',
    },
    {
      path: '/:pathMatch(.*)*',
      redirect: '/ai',
    },
  ],
})

export default router
