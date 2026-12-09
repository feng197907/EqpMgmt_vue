import api from './auth'

export async function getSignatures(recordType, recordId, signMeaning) {
  const params = {}
  if (recordType) params.record_type = recordType
  if (recordId) params.record_id = recordId
  if (signMeaning) params.sign_meaning = signMeaning
  const res = await api.get('/api/v1/esign/', { params })
  return res.data
}

export async function createSignature(data) {
  const res = await api.post('/api/v1/esign/', data)
  return res.data
}

export async function getLockoutStatus(username) {
  const params = username ? { username } : {}
  const res = await api.get('/api/v1/esign/lockout-status', { params })
  return res.data
}

export async function unlockSignature(username, adminPassword) {
  const res = await api.post('/api/v1/esign/unlock', {
    username, admin_password: adminPassword,
  })
  return res.data
}

// NOTE: signatures are immutable under 21 CFR Part 11 — no delete API.
