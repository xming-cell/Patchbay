import { createRouter, createWebHistory } from 'vue-router'

import AiView from '../views/AiView.vue'
import EnvView from '../views/EnvView.vue'
import HistoryView from '../views/HistoryView.vue'
import PackagesView from '../views/PackagesView.vue'
import PortsView from '../views/PortsView.vue'
import StyleGuideView from '../views/StyleGuideView.vue'
import ToolConfigView from '../views/ToolConfigView.vue'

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
      component: PackagesView,
    },
    {
      path: '/tool-config',
      name: 'tool-config',
      component: ToolConfigView,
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
