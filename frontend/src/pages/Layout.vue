<template>
  <el-container class="app-shell">
    <!-- 移动端抽屉遮罩 -->
    <div v-if="isMobile && mobileOpen" class="sidebar-mask" @click="closeMobileNav"></div>

    <!-- ── 侧边栏 ─────────────────────────────────────────── -->
    <el-aside
      class="sidebar"
      :class="{
        'is-mobile': isMobile,
        'is-open': mobileOpen,
        'is-collapsed': collapsed && !isMobile,
      }"
      :width="isMobile ? '248px' : sidebarWidth"
    >
      <!-- Logo 区域 -->
      <div class="sidebar-logo">
        <div class="sidebar-logo-mark">
          <svg width="16" height="16" viewBox="0 0 16 16" fill="none" aria-hidden="true">
            <rect width="6.4" height="6.4" rx="1.6" fill="currentColor" />
            <rect x="9.6" width="6.4" height="6.4" rx="1.6" fill="currentColor" opacity="0.55" />
            <rect y="9.6" width="6.4" height="6.4" rx="1.6" fill="currentColor" opacity="0.55" />
            <rect x="9.6" y="9.6" width="6.4" height="6.4" rx="1.6" fill="currentColor" opacity="0.25" />
          </svg>
        </div>
        <transition name="fade">
          <div v-if="!collapsed || isMobile" class="sidebar-logo-text">
            <span class="sidebar-logo-name">DMS</span>
            <span class="sidebar-logo-desc">设备管理系统</span>
          </div>
        </transition>
        <el-icon v-if="!isMobile" class="sidebar-collapse-btn" @click="toggleCollapse">
          <Fold v-if="!collapsed" />
          <Expand v-else />
        </el-icon>
        <el-icon v-else class="sidebar-collapse-btn" @click="closeMobileNav">
          <Close />
        </el-icon>
      </div>

      <!-- 导航菜单 -->
      <div class="sidebar-nav">
        <div class="nav-section-label" v-if="!collapsed || isMobile">主要功能</div>
        <el-menu
          :default-active="activeMenu"
          class="sidebar-menu"
          :collapse="collapsed && !isMobile"
          :collapse-transition="false"
          router
        >
          <el-menu-item v-if="hasPerm('dashboard')" index="/dashboard">
            <el-icon><HomeFilled /></el-icon>
            <template #title>仪表盘</template>
          </el-menu-item>
          <el-menu-item v-if="hasPerm('reminders')" index="/reminders">
            <el-icon><Bell /></el-icon>
            <template #title>
              <span>提醒中心</span>
              <span v-if="reminderTotal > 0" class="nav-badge">{{ reminderTotal > 99 ? '99+' : reminderTotal }}</span>
            </template>
          </el-menu-item>
          <el-menu-item v-if="hasPerm('devices')" index="/devices">
            <el-icon><Monitor /></el-icon>
            <template #title>设备管理</template>
          </el-menu-item>
          <el-menu-item v-if="hasPerm('documents')" index="/documents">
            <el-icon><Document /></el-icon>
            <template #title>文档管理</template>
          </el-menu-item>
          <el-menu-item v-if="hasPerm('doc_upload')" index="/documents/upload">
            <el-icon><Upload /></el-icon>
            <template #title>上传文档</template>
          </el-menu-item>
          <el-menu-item v-if="hasPerm('approvals')" index="/approvals">
            <el-icon><Check /></el-icon>
            <template #title>
              <span>审批任务</span>
            </template>
          </el-menu-item>
          <el-menu-item v-if="hasPerm('maintenance')" index="/maintenance">
            <el-icon><Tools /></el-icon>
            <template #title>维护管理</template>
          </el-menu-item>
          <el-menu-item v-if="hasPerm('maintenance')" index="/work-orders">
            <el-icon><Tickets /></el-icon>
            <template #title>维护工单</template>
          </el-menu-item>
          <el-menu-item v-if="hasPerm('calibration')" index="/calibration">
            <el-icon><Odometer /></el-icon>
            <template #title>计量校准</template>
          </el-menu-item>
          <el-menu-item v-if="hasPerm('spare_parts')" index="/spare-parts">
            <el-icon><Box /></el-icon>
            <template #title>备件管理</template>
          </el-menu-item>
          <el-menu-item v-if="hasPerm('borrowing')" index="/borrowing">
            <el-icon><Reading /></el-icon>
            <template #title>借阅管理</template>
          </el-menu-item>
        </el-menu>

        <div class="nav-section-label" v-if="!collapsed" style="margin-top:16px;">系统管理</div>
        <el-menu
          :default-active="activeMenu"
          class="sidebar-menu"
          :collapse="collapsed && !isMobile"
          :collapse-transition="false"
          router
        >
          <!-- 用户管理：按 users 权限显示，带密码申请徽章 -->
          <el-menu-item v-if="hasPerm('users')" index="/users">
            <el-icon><User /></el-icon>
            <template #title>
              <span>用户管理</span>
              <span v-if="pendingResetCount > 0" class="nav-badge">{{ pendingResetCount > 99 ? '99+' : pendingResetCount }}</span>
            </template>
          </el-menu-item>
          <el-menu-item v-if="hasPerm('search')" index="/search">
            <el-icon><Search /></el-icon>
            <template #title>全局搜索</template>
          </el-menu-item>
          <el-menu-item v-if="hasPerm('audit_logs')" index="/audit-logs">
            <el-icon><List /></el-icon>
            <template #title>审计日志</template>
          </el-menu-item>
          <el-menu-item v-if="hasPerm('esign')" index="/esign">
            <el-icon><EditPen /></el-icon>
            <template #title>电子签名</template>
          </el-menu-item>
          <el-menu-item v-if="hasPerm('settings')" index="/settings">
            <el-icon><Setting /></el-icon>
            <template #title>系统设置</template>
          </el-menu-item>
          <el-menu-item v-if="hasPerm('user_manual')" index="/user-manual">
            <el-icon><Reading /></el-icon>
            <template #title>用户手册</template>
          </el-menu-item>
        </el-menu>
      </div>

      <!-- 侧边栏底部用户信息 -->
      <div class="sidebar-footer" v-if="!collapsed || isMobile">
        <div class="sidebar-user">
          <div class="sidebar-user-avatar">
            {{ (user?.username || 'U')[0].toUpperCase() }}
          </div>
          <div class="sidebar-user-info">
            <div class="sidebar-user-name">{{ user?.username || '用户' }}</div>
            <div class="sidebar-user-role">{{ userRoleLabel(user?.role) }}</div>
          </div>
          <el-tooltip content="退出登录" placement="right">
            <el-icon class="sidebar-logout-btn" @click="logout">
              <SwitchButton />
            </el-icon>
          </el-tooltip>
        </div>
      </div>
    </el-aside>

    <!-- ── 主体区域 ──────────────────────────────────────── -->
    <el-container class="main-container">
      <!-- 顶栏 -->
      <el-header class="app-header">
        <!-- 左侧：移动端汉堡按钮 + 面包屑/页面名 -->
        <div class="header-left">
          <button
            v-if="isMobile"
            class="header-menu-btn"
            type="button"
            aria-label="打开导航菜单"
            @click="openMobileNav"
          >
            <span></span><span></span><span></span>
          </button>
          <el-breadcrumb v-if="!isMobile" separator="/">
            <el-breadcrumb-item :to="{ path: '/dashboard' }">首页</el-breadcrumb-item>
            <el-breadcrumb-item v-if="currentPage && currentPage !== '仪表盘'">{{ currentPage }}</el-breadcrumb-item>
          </el-breadcrumb>
          <span v-else class="header-page-name">DMS 设备管理</span>
        </div>

        <!-- 右侧操作区 -->
        <div class="header-right">
          <button
            v-if="!isMobile"
            type="button"
            class="header-search"
            @click="$router.push('/search')"
          >
            <el-icon><Search /></el-icon>
            <span class="header-search-hint">搜索设备、文档</span>
            <kbd>⌘K</kbd>
          </button>

          <!-- admin 密码重置提醒铃铛 -->
          <el-tooltip
            v-if="isAdmin && pendingResetCount > 0"
            :content="`${pendingResetCount} 条密码重置申请待处理`"
            placement="bottom"
          >
            <div class="header-bell-wrap" @click="$router.push('/users')">
              <el-icon class="header-action-btn header-bell"><Bell /></el-icon>
              <span class="header-bell-badge">{{ pendingResetCount > 9 ? '9+' : pendingResetCount }}</span>
            </div>
          </el-tooltip>

          <el-tooltip v-else content="搜索" placement="bottom">
            <el-icon v-if="isMobile" class="header-action-btn" @click="$router.push('/search')">
              <Search />
            </el-icon>
          </el-tooltip>

          <div class="header-divider"></div>
          <router-link to="/profile" class="header-user">
            <div class="header-user-avatar">
              {{ (user?.username || 'U')[0].toUpperCase() }}
            </div>
            <span class="header-user-name">{{ user?.username || '用户' }}</span>
            <el-tag size="small" class="header-role-tag">{{ userRoleLabel(user?.role) }}</el-tag>
          </router-link>
        </div>
      </el-header>

      <!-- 内容区 -->
      <el-main class="app-main">
        <router-view />
      </el-main>
    </el-container>
  </el-container>
</template>

<script>
import { ref, computed, onMounted, onUnmounted, watch } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import {
  HomeFilled, Document, Upload, Check, Tools, Monitor,
  User, Box, Reading, Search, List, Setting, UserFilled, Odometer, Tickets,
  Fold, Expand, SwitchButton, Bell, EditPen, Close
} from '@element-plus/icons-vue'
import api from '../api/auth'
import { setCurrentUser, clearPermissions, hasPerm } from '../utils/permissions'
import { userRoleLabel } from '../utils/fieldLabels'
import { on as onAppEvent, off as offAppEvent } from '../utils/appEvents'

// 移动端断点：与 theme.css 中的媒体查询保持一致
const MOBILE_QUERY = '(max-width: 768px)'

const PAGE_NAMES = {
  '/dashboard': '仪表盘',
  '/reminders': '提醒中心',
  '/devices': '设备管理',
  '/documents': '文档管理',
  '/documents/upload': '上传文档',
  '/approvals': '审批任务',
  '/maintenance': '维护管理',
  '/work-orders': '维护工单',
  '/calibration': '计量校准',
  '/spare-parts': '备件管理',
  '/borrowing': '借阅管理',
  '/users': '用户管理',
  '/search': '全局搜索',
  '/audit-logs': '审计日志',
  '/settings': '系统设置',
  '/user-manual': '用户手册',
  '/profile': '个人设置',
  '/esign': '电子签章',
}

export default {
  name: 'AppLayout',
  components: {
    HomeFilled, Document, Upload, Check, Tools, Monitor,
    User, Box, Reading, Search, List, Setting, UserFilled, Odometer, Tickets,
    Fold, Expand, SwitchButton, Bell, EditPen, Close
  },
  setup() {
    const router = useRouter()
    const route = useRoute()
    const user = ref(null)
    const collapsed = ref(false)
    const pendingResetCount = ref(0)
    const reminderTotal = ref(0)
    let pollTimer = null

    // ── 移动端抽屉状态 ────────────────────────────────
    // 首屏就按真实视口初始化，避免桌面布局闪一下
    const isMobile = ref(
      typeof window !== 'undefined' && window.matchMedia(MOBILE_QUERY).matches
    )
    const mobileOpen = ref(false)
    let mql = null
    const onMqlChange = (e) => {
      isMobile.value = e.matches
      if (!e.matches) mobileOpen.value = false
    }

    // 折叠宽度与 theme.css 的 --sidebar-collapsed 保持一致（56px：
    // 24px 图标 + 8px 内边距 × 2 左右，视觉上比 Element 默认的 64px 更紧凑）
    const sidebarWidth = computed(() => collapsed.value ? '56px' : '240px')

    const isAdmin = computed(() => user.value?.role === 'admin')
    // 电子签名菜单：与后端 require_role 保持一致
    const isEsSigner = computed(() => ['admin', 'qa_manager', 'validation_engineer'].includes(user.value?.role))

    const activeMenu = computed(() => {
      const path = route.path
      if (path.startsWith('/maintenance')) return '/maintenance'
      if (path.startsWith('/documents/upload')) return '/documents/upload'
      return path
    })

    const currentPage = computed(() => {
      const path = route.path
      if (path.startsWith('/maintenance')) return PAGE_NAMES['/maintenance']
      return PAGE_NAMES[path] || ''
    })

    const toggleCollapse = () => {
      // 移动端汉堡按钮等同于打开抽屉
      if (isMobile.value) {
        mobileOpen.value = !mobileOpen.value
        return
      }
      collapsed.value = !collapsed.value
    }

    const openMobileNav = () => {
      if (isMobile.value) mobileOpen.value = true
    }
    const closeMobileNav = () => {
      mobileOpen.value = false
    }

    // 抽屉打开时锁定背景滚动
    watch(mobileOpen, (open) => {
      document.body.style.overflow = open ? 'hidden' : ''
    })

    // 切换路由后自动收起抽屉
    watch(() => route.path, () => {
      if (mobileOpen.value) mobileOpen.value = false
    })

    const fetchMe = async () => {
      try {
        const res = await api.get('/api/v1/auth/me')
        user.value = res.data
        // 缓存角色与权限清单，供菜单/路由守卫使用
        setCurrentUser({ role: res.data?.role, permissions: res.data?.permissions })
        // 如果是 admin，立即拉取待处理数
        if (res.data?.role === 'admin') {
          fetchPendingCount()
        }
      } catch (e) {
        console.error('获取用户信息失败', e)
      }
    }

    const fetchPendingCount = async () => {
      // 仅 admin 才有权限访问此接口，非 admin 直接跳过
      if (!isAdmin.value) return
      try {
        // 使用 /resets?status=pending 获取数量，兼容旧版后端（无 /count 接口）
        const res = await api.get('/api/v1/password/resets', { params: { status: 'pending' } })
        pendingResetCount.value = Array.isArray(res.data) ? res.data.length : 0
      } catch (e) {
        // 请求失败时静默忽略（例如网络错误或权限不足）
        pendingResetCount.value = 0
      }
    }

    const fetchReminderTotal = async () => {
      // 提醒中心对所有已登录用户开放
      try {
        const res = await api.get('/api/v1/dashboard/reminders', { params: { days: 30 } })
        reminderTotal.value = res.data?.summary?.total || 0
      } catch (e) {
        reminderTotal.value = 0
      }
    }

    // 业务页面处理完申请后主动通知布局层，立刻刷新角标
    const refreshBadgesAfterAction = () => {
      fetchPendingCount()
      fetchReminderTotal()
    }

    const startPoll = () => {
      // 首屏立即拉取一次提醒总数
      fetchReminderTotal()
      // 每 60 秒轮询一次
      pollTimer = setInterval(() => {
        fetchReminderTotal()
        if (isAdmin.value) fetchPendingCount()
      }, 60000)
    }

    const logout = () => {
      localStorage.removeItem('access_token')
      localStorage.removeItem('refresh_token')
      clearPermissions()
      delete api.defaults.headers.common['Authorization']
      router.push('/login')
    }

    onMounted(() => {
      mql = window.matchMedia(MOBILE_QUERY)
      isMobile.value = mql.matches
      if (mql.addEventListener) mql.addEventListener('change', onMqlChange)
      else if (mql.addListener) mql.addListener(onMqlChange)
      fetchMe()
      startPoll()
      onAppEvent('business-action-completed', refreshBadgesAfterAction)
    })

    onUnmounted(() => {
      offAppEvent('business-action-completed', refreshBadgesAfterAction)
      if (pollTimer) clearInterval(pollTimer)
      if (mql) {
        if (mql.removeEventListener) mql.removeEventListener('change', onMqlChange)
        else if (mql.removeListener) mql.removeListener(onMqlChange)
      }
      document.body.style.overflow = ''
    })

    return {
      user, collapsed, sidebarWidth, activeMenu, currentPage,
      isAdmin, isEsSigner, hasPerm, pendingResetCount, reminderTotal, userRoleLabel,
      toggleCollapse, logout, fetchPendingCount, fetchReminderTotal,
      isMobile, mobileOpen, openMobileNav, closeMobileNav,
    }
  },
}
</script>

<style scoped>
/* ── 整体布局 ─────────────────────────────────── */
.app-shell {
  height: 100vh;
  background: var(--content-bg);
}

/* ── 侧边栏 ───────────────────────────────────── */
.sidebar {
  background: var(--sidebar-bg);
  display: flex;
  flex-direction: column;
  transition: width 0.25s ease;
  flex-shrink: 0;
  overflow: hidden;
  position: relative;
}

/* Logo */
.sidebar-logo {
  height: var(--header-height);
  display: flex;
  align-items: center;
  padding: 0 18px;
  border-bottom: 1px solid var(--sidebar-border);
  gap: 11px;
  flex-shrink: 0;
}

.sidebar-logo-mark {
  width: 32px;
  height: 32px;
  background: rgba(255, 255, 255, 0.08);
  border: 1px solid rgba(255, 255, 255, 0.09);
  border-radius: 9px;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
  color: #F2F4F7;
}

.sidebar-logo-text {
  display: flex;
  flex-direction: column;
  justify-content: center;
  gap: 1px;
  flex: 1;
  min-width: 0;
  overflow: hidden;
}

.sidebar-logo-name {
  font-size: 14px;
  font-weight: 700;
  color: #fff;
  letter-spacing: 0.6px;
  line-height: 1.2;
  white-space: nowrap;
}

.sidebar-logo-desc {
  font-size: 10.5px;
  color: rgba(152, 162, 179, 0.9);
  line-height: 1.3;
  white-space: nowrap;
  letter-spacing: 0.2px;
}

.sidebar-collapse-btn {
  color: rgba(152, 162, 179, 0.75);
  cursor: pointer;
  font-size: 17px;
  flex-shrink: 0;
  transition: color 0.15s;
}
.sidebar-collapse-btn:hover { color: #E4E7EC; }

/* 折叠态：侧栏只有 64px，必须收起 logo 图标与内边距，
   否则展开按钮会被 .sidebar 的 overflow:hidden 裁掉、点不到 */
.sidebar.is-collapsed .sidebar-logo {
  padding: 0;
  justify-content: center;
  gap: 0;
}
.sidebar.is-collapsed .sidebar-logo-mark {
  display: none;
}
.sidebar.is-collapsed .sidebar-collapse-btn {
  width: 34px;
  height: 34px;
  display: flex;
  align-items: center;
  justify-content: center;
  border-radius: 8px;
  font-size: 18px;
}
.sidebar.is-collapsed .sidebar-collapse-btn:hover {
  background: rgba(255, 255, 255, 0.08);
}

/* 导航 */
.sidebar-nav {
  flex: 1;
  overflow-y: auto;
  padding: 10px 0 12px;
}

.nav-section-label {
  font-size: 10.5px;
  font-weight: 600;
  color: rgba(152, 162, 179, 0.62);
  letter-spacing: 1.2px;
  padding: 10px 18px 6px;
  margin-top: 2px;
}

/* 菜单全局色 */
:deep(.sidebar-menu) {
  background: transparent !important;
  border-right: none !important;
  padding: 0 12px;
}

:deep(.sidebar-menu .el-menu-item) {
  border-radius: 8px !important;
  margin: 1px 0 !important;
  height: 38px !important;
  line-height: 38px !important;
  font-size: 13.5px !important;
  font-weight: 500 !important;
  color: var(--sidebar-text) !important;
  transition: background 0.15s ease, color 0.15s ease !important;
  position: relative;
}

:deep(.sidebar-menu .el-menu-item:hover) {
  background: rgba(255, 255, 255, 0.05) !important;
  color: var(--sidebar-text-hover) !important;
}

:deep(.sidebar-menu .el-menu-item.is-active) {
  background: rgba(255, 255, 255, 0.07) !important;
  color: #FFFFFF !important;
  font-weight: 600 !important;
}

:deep(.sidebar-menu .el-menu-item.is-active::before) {
  content: '';
  position: absolute;
  left: -12px;
  top: 50%;
  transform: translateY(-50%);
  width: 3px;
  height: 20px;
  background: var(--sidebar-active-indicator);
  border-radius: 0 3px 3px 0;
}

:deep(.sidebar-menu .el-menu-item .el-icon) {
  font-size: 16px !important;
  color: inherit !important;
  margin-right: 10px !important;
}

/* 折叠态：侧栏 56px，图标必须落在正中。
   注意 el-menu--collapse 与 sidebar-menu 是同一个元素，选择器不能再嵌套一层，
   否则规则永远不生效；同时要压掉基础样式里的 padding 与图标 margin-right，
   否则图标会被挤偏。 */
.sidebar.is-collapsed :deep(.sidebar-menu.el-menu--collapse) {
  width: 100% !important;
  padding: 0 8px;
}

.sidebar.is-collapsed :deep(.sidebar-menu .el-menu-item) {
  padding: 0 !important;
  height: 36px !important;
  line-height: 36px !important;
  justify-content: center;
}

/* 折叠时 Element Plus 会把图标包进绝对定位的 .el-menu-tooltip__trigger，
   它还带着 0 20px 的内边距，是图标偏左的另一个原因 */
.sidebar.is-collapsed :deep(.el-menu-tooltip__trigger) {
  padding: 0 !important;
  justify-content: center;
}

.sidebar.is-collapsed :deep(.sidebar-menu .el-menu-item .el-icon) {
  width: 24px;
  margin-right: 0 !important;
  display: inline-flex;
  align-items: center;
  justify-content: center;
}

/* 选中亮条贴到侧栏左边缘（菜单有 8px 内边距，故 -8px） */
.sidebar.is-collapsed :deep(.sidebar-menu .el-menu-item.is-active::before) {
  left: -8px;
  width: 2px;
  height: 16px;
}

/* 折叠态隐藏导航滚动条：8px 滚动条会吃掉 56px 里的宽度，图标随即偏左；
   鼠标滚轮与触控板仍可正常滚动 */
.sidebar.is-collapsed .sidebar-nav {
  scrollbar-width: none;
  -ms-overflow-style: none;
}
.sidebar.is-collapsed .sidebar-nav::-webkit-scrollbar {
  width: 0;
}

/* 展开态：深色侧栏上的默认浅灰滚动条过于抢眼，压暗以贴合背景 */
.sidebar-nav::-webkit-scrollbar {
  width: 6px;
}
.sidebar-nav::-webkit-scrollbar-thumb {
  background: rgba(255, 255, 255, 0.14);
  border: none;
  border-radius: 99px;
}
.sidebar-nav::-webkit-scrollbar-thumb:hover {
  background: rgba(255, 255, 255, 0.24);
}

/* 菜单徽章
   不用 el-badge：它只为「挂在图标右上角」设计，内部是绝对定位的 sup，
   放进菜单标题（flex 行）里会整体下沉约 11px，还要跟父级行高耦合。
   这里用 flex 行内元素，垂直居中与右侧对齐都由布局保证。 */
.nav-badge {
  margin-left: auto;
  flex: 0 0 auto;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  min-width: 18px;
  height: 18px;
  padding: 0 5px;
  box-sizing: border-box;
  border-radius: 999px;
  background: var(--red-500);
  color: #fff;
  font-size: 11px;
  font-weight: 600;
  line-height: 1;
  letter-spacing: 0.2px;
}

/* 侧边栏底部 */
.sidebar-footer {
  padding: 10px;
  border-top: 1px solid var(--sidebar-border);
  flex-shrink: 0;
}

.sidebar-user {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 8px 8px;
  border-radius: 8px;
  cursor: default;
}

.sidebar-user-avatar {
  width: 32px;
  height: 32px;
  border-radius: 9px;
  background: rgba(255, 255, 255, 0.1);
  border: 1px solid rgba(255, 255, 255, 0.08);
  color: #E4E7EC;
  font-size: 13px;
  font-weight: 600;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
}

.sidebar-user-info {
  flex: 1;
  overflow: hidden;
}

.sidebar-user-name {
  font-size: 13px;
  font-weight: 600;
  color: #F2F4F7;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.sidebar-user-role {
  font-size: 11px;
  color: rgba(152, 162, 179, 0.8);
  margin-top: 1px;
}

.sidebar-logout-btn {
  color: rgba(152, 162, 179, 0.7);
  cursor: pointer;
  font-size: 16px;
  flex-shrink: 0;
  transition: color 0.15s;
}
.sidebar-logout-btn:hover { color: #F97066; }

/* ── 主容器 ───────────────────────────────────── */
.main-container {
  flex: 1;
  display: flex;
  flex-direction: column;
  min-width: 0;
}

/* ── 顶栏 ─────────────────────────────────────── */
.app-header {
  height: var(--header-height) !important;
  background: #fff;
  border-bottom: 1px solid var(--border-subtle);
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 0 24px;
  flex-shrink: 0;
  gap: 16px;
}

.header-left { min-width: 0; }

:deep(.el-breadcrumb__separator) { color: var(--gray-300) !important; }
:deep(.el-breadcrumb__item:last-child .el-breadcrumb__inner) {
  color: var(--gray-800) !important;
  font-weight: 600;
}

.header-right {
  display: flex;
  align-items: center;
  gap: 10px;
  flex-shrink: 0;
}

/* 顶栏搜索触发器：给顶栏一个真实功能，而不是三个孤零零的图标 */
.header-search {
  display: flex;
  align-items: center;
  gap: 8px;
  height: 34px;
  padding: 0 10px 0 11px;
  border: 1px solid var(--gray-200);
  background: var(--gray-50);
  border-radius: 8px;
  cursor: pointer;
  color: var(--gray-500);
  font-family: inherit;
  transition: border-color 0.15s, background 0.15s;
}

.header-search:hover {
  background: #fff;
  border-color: var(--gray-300);
}

.header-search .el-icon { font-size: 15px; }

.header-search-hint {
  font-size: 13px;
  color: var(--gray-400);
  white-space: nowrap;
}

.header-search kbd {
  font-family: inherit;
  font-size: 11px;
  line-height: 1;
  color: var(--gray-400);
  background: #fff;
  border: 1px solid var(--gray-200);
  border-radius: 5px;
  padding: 3px 5px;
  margin-left: 12px;
}

.header-action-btn {
  font-size: 18px;
  color: var(--gray-500);
  cursor: pointer;
  transition: color 0.15s;
}
.header-action-btn:hover { color: var(--brand-500); }

/* 顶栏铃铛 */
.header-bell-wrap {
  position: relative;
  display: flex;
  align-items: center;
  cursor: pointer;
}

.header-bell {
  font-size: 19px;
  color: var(--gray-500) !important;
}

.header-bell-wrap:hover .header-bell { color: var(--brand-500) !important; }

.header-bell-badge {
  position: absolute;
  top: -4px;
  right: -7px;
  background: var(--red-500);
  color: #fff;
  font-size: 10px;
  font-weight: 600;
  border-radius: 999px;
  padding: 1px 5px;
  line-height: 14px;
  min-width: 16px;
  text-align: center;
  border: 1.5px solid #fff;
}

.header-divider {
  width: 1px;
  height: 20px;
  background: var(--el-border-color);
}

.header-user {
  display: flex;
  align-items: center;
  gap: 8px;
  text-decoration: none;
  padding: 4px 8px;
  border-radius: 9px;
  transition: background 0.15s;
}
.header-user:hover { background: var(--gray-50); }

.header-user-avatar {
  width: 30px;
  height: 30px;
  border-radius: 8px;
  background: linear-gradient(135deg, #EEF3FF 0%, #DCE6FE 100%);
  color: var(--brand-600);
  font-size: 13px;
  font-weight: 700;
  display: flex;
  align-items: center;
  justify-content: center;
}

.header-user-name {
  font-size: 13px;
  font-weight: 500;
  color: var(--text-strong);
}

.header-role-tag {
  background: var(--gray-100) !important;
  color: var(--gray-600) !important;
  border: none !important;
  font-size: 11px !important;
  padding: 0 6px !important;
  height: 20px !important;
  line-height: 20px !important;
}

/* ── 内容区 ───────────────────────────────────── */
.app-main {
  padding: var(--page-padding) !important;
  background: var(--surface-page);
  flex: 1;
  overflow-y: auto;
}

/* ── 过渡动画 ─────────────────────────────────── */
.fade-enter-active,
.fade-leave-active { transition: opacity 0.15s; }
.fade-enter-from,
.fade-leave-to { opacity: 0; }

/* ── 移动端（≤768px）：侧边栏改抽屉 ─────────────── */
.sidebar-mask {
  position: fixed;
  inset: 0;
  background: rgba(15, 23, 42, 0.5);
  z-index: 2000;
  animation: mask-in 0.2s ease;
}

@keyframes mask-in {
  from { opacity: 0; }
  to { opacity: 1; }
}

.sidebar.is-mobile {
  position: fixed;
  top: 0;
  bottom: 0;
  left: 0;
  z-index: 2001;
  transform: translateX(-100%);
  transition: transform 0.24s cubic-bezier(0.4, 0, 0.2, 1);
  box-shadow: 4px 0 24px rgba(15, 23, 42, 0.28);
  will-change: transform;
}

.sidebar.is-mobile.is-open {
  transform: translateX(0);
}

/* 汉堡按钮 */
.header-menu-btn {
  display: flex;
  flex-direction: column;
  justify-content: center;
  gap: 4px;
  width: 34px;
  height: 34px;
  padding: 0 7px;
  margin-right: 8px;
  border: none;
  background: transparent;
  border-radius: 6px;
  cursor: pointer;
  -webkit-tap-highlight-color: transparent;
}
.header-menu-btn span {
  display: block;
  height: 2px;
  width: 100%;
  background: var(--el-text-color-regular);
  border-radius: 2px;
  transition: background 0.15s;
}
.header-menu-btn:active { background: var(--el-fill-color); }

.header-page-name {
  font-size: 15px;
  font-weight: 600;
  color: var(--el-text-color-primary);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

@media (max-width: 768px) {
  /* 用 dvh 规避 iOS/安卓地址栏导致的 100vh 溢出 */
  .app-shell { height: 100dvh; }

  .app-header {
    height: 52px !important;
    padding: 0 12px;
  }

  .header-left {
    display: flex;
    align-items: center;
    min-width: 0;
    flex: 1;
  }

  .header-right { gap: 8px; }

  /* 窄屏只留头像，隐藏用户名与角色标签 */
  .header-user { padding: 4px; }
  .header-user-name,
  .header-role-tag,
  .header-divider { display: none !important; }

  .header-action-btn { font-size: 20px; }
  .header-bell { font-size: 22px; }

  /* 内容区留白收紧，底部预留安全区 */
  .app-main {
    padding: 12px 12px calc(12px + env(safe-area-inset-bottom)) !important;
    -webkit-overflow-scrolling: touch;
  }
}

/* 超窄屏（≤360px）进一步压缩 */
@media (max-width: 360px) {
  .app-header { padding: 0 8px; }
  .app-main { padding: 8px 8px calc(8px + env(safe-area-inset-bottom)) !important; }
}
</style>
