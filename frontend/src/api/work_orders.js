import api from './auth'

export async function listWorkOrderTemplates() {
  const res = await api.get('/api/v1/maintenance/templates')
  return res.data
}

export async function createWorkOrderTemplate(data) {
  const res = await api.post('/api/v1/maintenance/templates', data)
  return res.data
}

export async function listWorkOrders(params) {
  const res = await api.get('/api/v1/maintenance/work-orders', { params })
  return res.data
}

export async function getWorkOrderStats() {
  const res = await api.get('/api/v1/maintenance/work-orders/stats')
  return res.data
}

export async function createWorkOrder(data) {
  const res = await api.post('/api/v1/maintenance/work-orders', data)
  return res.data
}

export async function getWorkOrder(id) {
  const res = await api.get(`/api/v1/maintenance/work-orders/${id}`)
  return res.data
}

export async function startWorkOrder(id) {
  const res = await api.post(`/api/v1/maintenance/work-orders/${id}/start`)
  return res.data
}

export async function executeWorkOrder(id, data) {
  const res = await api.post(`/api/v1/maintenance/work-orders/${id}/execute`, data)
  return res.data
}

export async function submitWorkOrder(id) {
  const res = await api.post(`/api/v1/maintenance/work-orders/${id}/submit`)
  return res.data
}

export async function acceptWorkOrder(id) {
  const res = await api.post(`/api/v1/maintenance/work-orders/${id}/accept`)
  return res.data
}

export async function cancelWorkOrder(id, reason) {
  const res = await api.post(`/api/v1/maintenance/work-orders/${id}/cancel`, null, {
    params: { reason },
  })
  return res.data
}
