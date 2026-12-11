import api from './auth'

// 后端维护路由挂载在 /api/v1/maintenance 前缀下（见 backend/app/main.py），
// 因此完整路径是 /api/v1/maintenance/devices/{deviceId}/...
// 注意：不是 /api/v1/devices/{deviceId}/maintenance/...（旧版 Flask 路径），
// 用错前缀会得到 404 {"detail":"Not Found"}。
const BASE = (deviceId) => `/api/v1/maintenance/devices/${deviceId}`

export async function listMaintenancePlans(deviceId) {
  const res = await api.get(`${BASE(deviceId)}/plans`)
  return res.data
}

export async function createMaintenancePlan(deviceId, payload) {
  const res = await api.post(`${BASE(deviceId)}/plans`, payload)
  return res.data
}

// 软删除 = 停用：is_active 置 false，同类型可以重新建计划
export async function deleteMaintenancePlan(deviceId, planId) {
  const res = await api.delete(`${BASE(deviceId)}/plans/${planId}`)
  return res.data
}

export async function createMaintenanceRecord(deviceId, planId, payload) {
  const res = await api.post(`${BASE(deviceId)}/plans/${planId}/records`, payload)
  return res.data
}

export async function listMaintenanceRecords(deviceId, planId) {
  const res = await api.get(`${BASE(deviceId)}/plans/${planId}/records`)
  return res.data
}

export async function createRepairRecord(deviceId, payload) {
  const res = await api.post(`${BASE(deviceId)}/repair-records`, payload)
  return res.data
}

export async function listRepairRecords(deviceId) {
  const res = await api.get(`${BASE(deviceId)}/repair-records`)
  return res.data
}

// 维护历史（跨计划，按设备过滤），复用导出模块的 JSON 接口
export async function listMaintenanceHistory(deviceId) {
  const res = await api.get('/api/v1/maintenance-export/history-rows', {
    params: { device_id: deviceId },
  })
  return Array.isArray(res.data) ? res.data : []
}
