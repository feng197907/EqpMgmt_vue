import api from './auth'

// 权限项清单（admin）
export async function listPermissions() {
  const res = await api.get('/api/v1/permissions')
  return res.data
}

// 所有角色的权限映射（admin）
export async function listAllRolePermissions() {
  const res = await api.get('/api/v1/roles/permissions')
  return res.data
}

// 某角色的权限（admin）
export async function getRolePermissions(role) {
  const res = await api.get(`/api/v1/roles/${encodeURIComponent(role)}/permissions`)
  return res.data
}

// 保存某角色的权限（admin）
export async function updateRolePermissions(role, permissions) {
  const res = await api.put(
    `/api/v1/roles/${encodeURIComponent(role)}/permissions`,
    { permissions }
  )
  return res.data
}
