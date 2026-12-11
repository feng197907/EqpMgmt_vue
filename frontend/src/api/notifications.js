import api from './auth'

/** 读取通知配置（Webhook / SMTP 密码脱敏）。 */
export async function getNotificationConfig() {
  const res = await api.get('/api/v1/notifications/config')
  return res.data
}

/** 批量保存通知配置。 */
export async function updateNotificationConfig(values) {
  const res = await api.put('/api/v1/notifications/config', { values })
  return res.data
}

/** 预览即将推送的提醒内容（不发送）。 */
export async function previewNotification(days = 30) {
  const res = await api.get('/api/v1/notifications/preview', { params: { days } })
  return res.data
}

/** 立即推送一次提醒汇总。 */
export async function sendNotification(payload = {}) {
  const res = await api.post('/api/v1/notifications/send', payload)
  return res.data
}
