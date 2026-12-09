import api from './auth'

export async function listDeviceChanges(params) {
  const res = await api.get('/api/v1/device-changes/', { params })
  return res.data
}

export async function createDeviceChange(data) {
  const res = await api.post('/api/v1/device-changes/', data)
  return res.data
}

export async function decideDeviceChange(id, data) {
  const res = await api.post(`/api/v1/device-changes/${id}/decide`, data)
  return res.data
}
