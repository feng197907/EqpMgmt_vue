import api from './auth'

/** 全部设备可靠性概览（MTBF / MTTR / 可用率）。 */
export async function getReliabilityOverview(params = {}) {
  const res = await api.get('/api/v1/reliability', { params })
  return res.data
}

/** 单台设备可靠性指标。 */
export async function getDeviceReliability(deviceId, params = {}) {
  const res = await api.get(`/api/v1/reliability/${deviceId}`, { params })
  return res.data
}
