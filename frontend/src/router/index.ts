import { createRouter, createWebHistory } from 'vue-router'

import ConfigView from '../views/ConfigView.vue'
import EnvView from '../views/EnvView.vue'
import HomeView from '../views/HomeView.vue'

const router = createRouter({
  history: createWebHistory(import.meta.env.BASE_URL),
  routes: [
    {
      path: '/',
      name: 'home',
      component: HomeView,
    },
    {
      path: '/config',
      name: 'config',
      component: ConfigView,
    },
    {
      path: '/env',
      name: 'env',
      component: EnvView,
    },
  ],
})

export default router
