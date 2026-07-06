import { createRouter, createWebHistory } from 'vue-router'

const routes = [
  {
    path: '/',
    name: 'splash',
    component: () => import('@/views/SplashScreen.vue'),
    meta: { transition: 'fade' }
  },
  {
    path: '/app',
    name: 'app',
    component: () => import('@/views/AppLayout.vue'),
    meta: { transition: 'slide' }
  }
]

const router = createRouter({
  history: createWebHistory(),
  routes
})

export default router
