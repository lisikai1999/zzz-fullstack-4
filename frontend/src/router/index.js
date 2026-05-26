import { createRouter, createWebHistory } from 'vue-router'
import { useAuthStore } from '../stores/auth'

const routes = [
  {
    path: '/login',
    name: 'Login',
    component: () => import('../views/LoginView.vue'),
  },
  {
    path: '/oauth/callback',
    name: 'OAuthCallback',
    component: () => import('../views/OAuthCallback.vue'),
  },
  {
    path: '/',
    component: () => import('../components/layout/AppLayout.vue'),
    children: [
      { path: '', name: 'Dashboard', component: () => import('../views/DashboardView.vue') },
      { path: 'calendar', name: 'Calendar', component: () => import('../views/CalendarPage.vue') },
      { path: 'meetings', name: 'Meetings', component: () => import('../views/MeetingsPage.vue') },
      { path: 'teams', name: 'Teams', component: () => import('../views/TeamsPage.vue') },
      { path: 'notifications', name: 'Notifications', component: () => import('../views/NotificationsPage.vue') },
      { path: 'settings', name: 'Settings', component: () => import('../views/SettingsPage.vue') },
    ],
  },
]

const router = createRouter({
  history: createWebHistory(),
  routes,
})

router.beforeEach((to) => {
  const auth = useAuthStore()
  if (to.name !== 'Login' && to.name !== 'OAuthCallback' && !auth.isLoggedIn) {
    return { name: 'Login' }
  }
})

export default router
