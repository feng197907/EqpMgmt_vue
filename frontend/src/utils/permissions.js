/**
 * 前端权限工具 —— 菜单/按钮显隐的唯一入口。
 *
 * 权限来源：/api/v1/auth/me 返回的 permissions[]，由 Layout.vue 在登录后缓存。
 * 缓存键：dms_permissions（JSON 数组）；缓存角色：dms_role。
 * 兼容策略：
 *   - admin 永远拥有全部权限（与后端硬规则一致）。
 *   - 未缓存（老版本升级 / 首屏）时按"放行"处理，避免升级瞬间菜单全空；
 *     真正的拦截由后端 middleware 兜底，前端只负责体验。
 */

import { ref } from 'vue'

const PERMS_KEY = 'dms_permissions'
const ROLE_KEY = 'dms_role'

// 必须是响应式的：Layout 的菜单用 v-if="hasPerm(...)" 渲染，
// 若权限存在普通变量里，/auth/me 返回后模板不会重新求值，
// 表现为「登录后菜单还是上一个账号的，手动刷新才正常」。
const memoryPermissions = ref(null)
const memoryRole = ref(null)
let storageLoaded = false

function safeParse(value) {
  try {
    const parsed = JSON.parse(value)
    return Array.isArray(parsed) ? parsed : null
  } catch {
    return null
  }
}

/** 首次访问时从 localStorage 恢复缓存；之后一律以内存中的 ref 为准。 */
function ensureLoaded() {
  if (storageLoaded) return
  storageLoaded = true
  try {
    memoryRole.value = localStorage.getItem(ROLE_KEY)
    memoryPermissions.value = safeParse(localStorage.getItem(PERMS_KEY))
  } catch {
    memoryRole.value = null
    memoryPermissions.value = null
  }
}

/** 由 /auth/me 调用，写入缓存。 */
export function setCurrentUser({ role, permissions } = {}) {
  storageLoaded = true
  memoryRole.value = role || null
  memoryPermissions.value = Array.isArray(permissions) ? permissions.slice() : null
  try {
    if (role) localStorage.setItem(ROLE_KEY, role)
    else localStorage.removeItem(ROLE_KEY)
    if (memoryPermissions.value) localStorage.setItem(PERMS_KEY, JSON.stringify(memoryPermissions.value))
    else localStorage.removeItem(PERMS_KEY)
  } catch { /* localStorage disabled */ }
}

/** 读取当前角色（优先内存，其次 localStorage）。 */
export function currentRole() {
  ensureLoaded()
  return memoryRole.value
}

/** 读取权限集合；null 表示"未知"（未加载）。 */
export function currentPermissions() {
  ensureLoaded()
  return memoryPermissions.value
}

/**
 * 是否有某权限。
 * @param {string} key 权限 key，如 'devices' / 'users'
 * @returns {boolean}
 */
export function hasPerm(key) {
  if (!key) return true
  if (currentRole() === 'admin') return true
  const perms = currentPermissions()
  if (perms === null) return true // 未加载时放行，后端兜底
  return perms.includes(key)
}

/** 是否有任意一个权限。 */
export function hasAnyPerm(...keys) {
  if (!keys.length) return true
  if (currentRole() === 'admin') return true
  const perms = currentPermissions()
  if (perms === null) return true
  return keys.some((k) => perms.includes(k))
}

/** 是否拥有全部给定权限。 */
export function hasAllPerms(...keys) {
  if (currentRole() === 'admin') return true
  const perms = currentPermissions()
  if (perms === null) return true
  return keys.every((k) => perms.includes(k))
}

/** 退出登录时清空缓存。 */
export function clearPermissions() {
  storageLoaded = true
  memoryPermissions.value = null
  memoryRole.value = null
  try {
    localStorage.removeItem(PERMS_KEY)
    localStorage.removeItem(ROLE_KEY)
  } catch { /* ignore */ }
}

// 菜单权限 key 常量（与后端 core/permissions.py 保持一致）
export const PERMISSION_KEYS = {
  dashboard: 'dashboard',
  reminders: 'reminders',
  devices: 'devices',
  documents: 'documents',
  docUpload: 'doc_upload',
  approvals: 'approvals',
  maintenance: 'maintenance',
  calibration: 'calibration',
  spareParts: 'spare_parts',
  borrowing: 'borrowing',
  esign: 'esign',
  search: 'search',
  users: 'users',
  auditLogs: 'audit_logs',
  settings: 'settings',
  userManual: 'user_manual',
  roles: 'roles',
}

// 角色中文名（与后端 ROLE_LABELS 保持一致），用于列表展示兜底
export const ROLE_LABELS = {
  admin: '管理员',
  qa_manager: '质量经理',
  equipment_engineer: '设备工程师',
  validation_engineer: '验证工程师',
  archivist: '档案管理员',
  production_supervisor: '生产主管',
  metrology_engineer: '计量工程师',
}

export const ROLES = Object.keys(ROLE_LABELS)
