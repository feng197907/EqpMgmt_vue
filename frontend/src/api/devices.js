import api from './auth'

export async function listDevices(params) {
  const res = await api.get('/api/v1/devices/', { params })
  return res.data
}

export async function getDevice(id) {
  const res = await api.get(`/api/v1/devices/${id}`)
  return res.data
}

export async function createDevice(data) {
  const res = await api.post('/api/v1/devices/', data)
  return res.data
}

export async function updateDevice(id, data) {
  const res = await api.put(`/api/v1/devices/${id}`, data)
  return res.data
}

export async function deleteDevice(id) {
  const res = await api.delete(`/api/v1/devices/${id}`)
  return res.data
}

/** 导出设备台账（XLSX，P2-6）：带表头样式与筛选。 */
export async function exportDevices(params = {}) {
  const res = await api.get('/api/v1/devices/export', {
    params, responseType: 'blob',
  })
  const disposition = res.headers['content-disposition'] || ''
  const match = disposition.match(/filename="?([^";]+)"?/i)
  const filename = match ? match[1] : '设备台账.xlsx'
  const blob = new Blob([res.data], { type: res.headers['content-type'] || 'application/octet-stream' })
  const url = URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = url
  a.download = filename
  document.body.appendChild(a)
  a.click()
  document.body.removeChild(a)
  URL.revokeObjectURL(url)
  return filename
}

/** 下载设备导入模板（xlsx）。 */
export async function downloadDeviceImportTemplate() {
  const res = await api.get('/api/v1/devices/import-template', {
    responseType: 'blob',
  })
  return res
}

/** 批量导入设备。mode: upsert 覆盖同编码 / skip 跳过同编码。 */
export async function importDevices(file, mode = 'upsert') {
  const form = new FormData()
  form.append('file', file)
  const res = await api.post('/api/v1/devices/import', form, {
    params: { mode },
    headers: { 'Content-Type': 'multipart/form-data' },
  })
  return res.data
}
