import api from './auth'

/** 从响应头解析服务端给出的文件名（优先 RFC 5987 的 filename*） */
function filenameFromDisposition(cd) {
  if (!cd) return ''
  const m = cd.match(/filename\*=UTF-8''([^;]+)/i)
  if (m) {
    const raw = m[1].trim()
    try { return decodeURIComponent(raw) } catch { return raw }
  }
  const m2 = cd.match(/filename="?([^";]+)"?/i)
  return m2 ? m2[1].trim() : ''
}

const MIME_EXT = {
  'application/pdf': '.pdf',
  'application/msword': '.doc',
  'application/vnd.openxmlformats-officedocument.wordprocessingml.document': '.docx',
  'application/vnd.ms-excel': '.xls',
  'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet': '.xlsx',
  'application/vnd.ms-powerpoint': '.ppt',
  'application/vnd.openxmlformats-officedocument.presentationml.presentation': '.pptx',
  'image/jpeg': '.jpg',
  'image/png': '.png',
  'image/gif': '.gif',
  'text/plain': '.txt',
  'application/zip': '.zip',
}

/**
 * 保证文件名带扩展名。
 * 老数据的 doc_name 可能没后缀（如「HPLC 年度校准报告」），
 * 直接用它当下载名会导致本地文件打不开。
 */
function ensureExtension(name, contentType) {
  const base = name || 'document'
  if (/\.[A-Za-z][A-Za-z0-9]{0,4}$/.test(base)) return base
  const mime = String(contentType || '').split(';')[0].trim().toLowerCase()
  return `${base}${MIME_EXT[mime] || ''}`
}

/** 统一的 blob 保存：文件名优先用响应头，其次用传入名 */
function saveBlob(blob, filename) {
  const url = URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = url
  a.download = filename
  document.body.appendChild(a)
  a.click()
  document.body.removeChild(a)
  URL.revokeObjectURL(url)
}

export async function listDocuments(params) {
  const res = await api.get('/api/v1/documents/', { params })
  return res.data
}

export async function uploadDocument(formData) {
  const res = await api.post('/api/v1/documents/upload', formData, {
    headers: { 'Content-Type': 'multipart/form-data' }
  })
  return res.data
}

/**
 * 下载文档 — 通过 axios 携带 Authorization header 请求，拿到 Blob 后
 * 触发浏览器保存弹窗。不能用 window.open，因为浏览器直接打开 URL 不
 * 携带 Authorization header，会导致 401。
 */
export async function downloadDocument(docId, filename) {
  const res = await api.get(`/api/v1/documents/${docId}/download`, {
    responseType: 'blob',
  })
  const contentType = res.headers['content-type'] || 'application/octet-stream'
  const blob = new Blob([res.data], { type: contentType })
  const serverName = filenameFromDisposition(res.headers['content-disposition'])
  const finalName = ensureExtension(serverName || filename || `document_${docId}`, contentType)
  saveBlob(blob, finalName)
}

/**
 * 按筛选条件批量打包下载文档（ZIP），文件名由后端按设备命名。
 */
export async function downloadDocumentsZip(params) {
  const res = await api.get('/api/v1/documents/download-zip', {
    params,
    responseType: 'blob',
  })
  const serverName = filenameFromDisposition(res.headers['content-disposition'])
  const filename = ensureExtension(serverName || 'documents.zip', 'application/zip')
  const blob = new Blob([res.data], { type: 'application/zip' })
  saveBlob(blob, filename)
}

export async function submitDocument(docId) {
  const res = await api.post(`/api/v1/documents/${docId}/submit`)
  return res.data
}

/**
 * 在线预览文档（P2-2）。
 * 返回 { kind: 'pdf' | 'image' | 'text' | 'other', url, text }，
 * 由调用方决定渲染方式；url 为 blob URL，关闭预览时需 revoke。
 */
export async function fetchDocumentPreview(docId) {
  const res = await api.get(`/api/v1/documents/${docId}/preview`, {
    responseType: 'blob',
  })
  const contentType = String(res.headers['content-type'] || '').toLowerCase()
  const blob = new Blob([res.data], { type: contentType || 'application/octet-stream' })
  const url = URL.createObjectURL(blob)
  if (contentType.includes('application/pdf')) return { kind: 'pdf', url }
  if (contentType.startsWith('image/')) return { kind: 'image', url }
  if (contentType.startsWith('text/') || contentType.includes('csv')) {
    const text = await blob.text()
    return { kind: 'text', url, text }
  }
  return { kind: 'other', url }
}

export async function deleteDocument(docId) {
  const res = await api.delete(`/api/v1/documents/${docId}`)
  return res.data
}

/** 记录一次文档复审，并滚动下次复审日期。 */
export async function reviewDocument(docId, payload) {
  const res = await api.post(`/api/v1/documents/${docId}/review`, payload)
  return res.data
}

/** 登记完成校准：按校准日期 + 周期自动算出下次到期日。 */
export async function completeDocumentCalibration(docId, payload) {
  const res = await api.patch(`/api/v1/documents/${docId}/complete-calibration`, payload)
  return res.data
}

/** 导出文档清单（XLSX，P2-6）：带表头样式与筛选，文件名由后端给出。 */
export async function exportDocuments(params = {}) {
  const res = await api.get('/api/v1/documents/export', {
    params, responseType: 'blob',
  })
  const serverName = filenameFromDisposition(res.headers['content-disposition'])
  const filename = ensureExtension(serverName || '文档清单.xlsx', 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
  saveBlob(new Blob([res.data], { type: res.headers['content-type'] || 'application/octet-stream' }), filename)
  return filename
}

export async function listDocumentVersions(docId) {
  const res = await api.get(`/api/v1/documents/${docId}/versions`)
  return res.data
}

export async function downloadDocumentVersion(versionId, filename) {
  const res = await api.get(`/api/v1/documents/versions/${versionId}/download`, {
    responseType: 'blob',
  })
  const contentType = res.headers['content-type'] || 'application/octet-stream'
  const blob = new Blob([res.data], { type: contentType })
  const serverName = filenameFromDisposition(res.headers['content-disposition'])
  const finalName = ensureExtension(serverName || filename || `version_${versionId}`, contentType)
  saveBlob(blob, finalName)
}
