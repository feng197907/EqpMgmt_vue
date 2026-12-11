import api from './auth'

/** 校准档案列表（可按关键词 / 到期天数筛选）。 */
export async function listCalibrationProfiles(params) {
  const res = await api.get('/api/v1/calibration/profiles', { params })
  return res.data
}

/** 单台设备的校准档案，未建档返回 null。 */
export async function getCalibrationProfile(deviceId) {
  const res = await api.get(`/api/v1/calibration/devices/${deviceId}/profile`)
  return res.data
}

/** 创建或更新校准档案。 */
export async function saveCalibrationProfile(deviceId, data) {
  const res = await api.put(`/api/v1/calibration/devices/${deviceId}/profile`, data)
  return res.data
}

/** 某台设备的校准记录。 */
export async function listCalibrationRecords(deviceId) {
  const res = await api.get(`/api/v1/calibration/devices/${deviceId}/records`)
  return res.data
}

/** 新增一次校准记录。 */
export async function createCalibrationRecord(deviceId, data) {
  const res = await api.post(`/api/v1/calibration/devices/${deviceId}/records`, data)
  return res.data
}

/** 尚未建立校准档案的设备。 */
export async function listDevicesWithoutProfile() {
  const res = await api.get('/api/v1/calibration/devices/without-profile')
  return res.data
}
