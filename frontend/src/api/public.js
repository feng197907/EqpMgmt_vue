import axios from 'axios'

// 独立的 axios 实例：公开设备信息接口无需 token，也不应触发 401 刷新/跳登录。
const publicApi = axios.create({ baseURL: import.meta.env.VITE_API_BASE || '' })

/** 按设备编码查询公开台账信息（免登录，仅铭牌非敏感字段）。 */
export async function getPublicDeviceCard(deviceCode) {
  const res = await publicApi.get(
    `/api/v1/public/device-card/${encodeURIComponent(deviceCode)}`,
  )
  return res.data
}
