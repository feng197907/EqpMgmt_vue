import { createRouter, createWebHistory } from 'vue-router'
import Login from '../pages/Login.vue'
import Layout from '../pages/Layout.vue'
import { hasPerm } from '../utils/permissions'

const routes = [
  { path: '/', redirect: '/login' },
  { path: '/login', name: 'Login', component: Login },
  // 设备二维码扫码展示页（免登录，微信扫码直达）
  { path: '/device/:code', name: 'DeviceCard', component: () => import('../pages/DeviceCard.vue') },
  {
    path: '/',
    component: Layout,
    children: [
      {
        path: '/dashboard',
        name: 'Dashboard',
        component: () => import('../pages/Dashboard.vue'),
        meta: { permission: 'dashboard' },
      },
      {
        path: '/reminders',
        name: 'Reminders',
        component: () => import('../pages/Reminders.vue'),
        meta: { permission: 'reminders' },
      },
      {
        path: '/user-manual',
        name: 'UserManual',
        component: () => import('../pages/UserManual.vue'),
        meta: { permission: 'user_manual' },
      },
      {
        path: '/documents',
        name: 'Documents',
        component: () => import('../pages/Documents.vue'),
        meta: { permission: 'documents' },
      },
      {
        path: '/documents/upload',
        name: 'UploadDocument',
        component: () => import('../pages/UploadDocument.vue'),
        meta: { permission: 'doc_upload' },
      },
      {
        path: '/approvals',
        name: 'Approvals',
        component: () => import('../pages/Approvals.vue'),
        meta: { permission: 'approvals' },
      },
      {
        path: '/maintenance/:deviceId?',
        name: 'Maintenance',
        component: () => import('../pages/Maintenance.vue'),
        meta: { permission: 'maintenance' },
      },
      {
        path: '/calibration',
        name: 'Calibration',
        component: () => import('../pages/Calibration.vue'),
        meta: { permission: 'calibration' },
      },
      {
        path: '/work-orders',
        name: 'WorkOrders',
        component: () => import('../pages/WorkOrders.vue'),
        meta: { permission: 'maintenance' },
      },
      {
        path: '/devices',
        name: 'Devices',
        component: () => import('../pages/Devices.vue'),
        meta: { permission: 'devices' },
      },
      {
        path: '/devices/:id',
        name: 'DeviceDetail',
        component: () => import('../pages/DeviceDetail.vue'),
        meta: { permission: 'devices' },
      },
      {
        path: '/users',
        name: 'Users',
        component: () => import('../pages/Users.vue'),
        meta: { permission: 'users' },
      },
      {
        path: '/spare-parts',
        name: 'SpareParts',
        component: () => import('../pages/SpareParts.vue'),
        meta: { permission: 'spare_parts' },
      },
      {
        path: '/borrowing',
        name: 'Borrowing',
        component: () => import('../pages/Borrowing.vue'),
        meta: { permission: 'borrowing' },
      },
      {
        path: '/audit-logs',
        name: 'AuditLogs',
        component: () => import('../pages/AuditLogs.vue'),
        meta: { permission: 'audit_logs' },
      },
      {
        path: '/settings',
        name: 'Settings',
        component: () => import('../pages/Settings.vue'),
        meta: { permission: 'settings' },
      },
      {
        path: '/search',
        name: 'Search',
        component: () => import('../pages/Search.vue'),
        meta: { permission: 'search' },
      },
      {
        path: '/profile',
        name: 'Profile',
        component: () => import('../pages/Profile.vue'),
      },
      {
        path: '/esign',
        name: 'ESign',
        component: () => import('../pages/ESign.vue'),
        meta: { permission: 'esign' },
      },
    ],
  },
]

const router = createRouter({ history: createWebHistory(), routes })

export default router

// Auth + RBAC guard
// - 除 /login 外所有路由都需要有效 token
// - meta.permission：按 /auth/me 下发的权限清单拦截，无权限跳 /dashboard
// - 兼容旧的 meta.requiresAdmin（JWT role 判断）
// - 权限尚未加载时不拦截（Layout 挂载后会拉取），真正的强制拦截在后端 middleware
router.beforeEach((to, from, next) => {
  const publicPaths = ['/login']
  // 免登录的动态路径前缀（如设备二维码展示页）
  const publicPrefixes = ['/device/']
  const isPublic =
    publicPaths.includes(to.path) ||
    publicPrefixes.some((p) => to.path.startsWith(p))
  const token = localStorage.getItem('access_token')

  if (!token && !isPublic) {
    return next('/login')
  }
  if (token && to.path === '/login') {
    return next('/dashboard')
  }

  // Legacy admin-only guard
  if (to.meta?.requiresAdmin) {
    try {
      const payload = JSON.parse(atob(token.split('.')[1]))
      if (payload.role !== 'admin') {
        return next('/dashboard')
      }
    } catch {
      return next('/login')
    }
  }

  // Permission-based guard
  if (to.meta?.permission && !hasPerm(to.meta.permission)) {
    return next('/dashboard')
  }

  return next()
})
