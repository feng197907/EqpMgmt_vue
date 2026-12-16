/**
 * 后端 datetime.utcnow() 写入的是「无时区标识的 UTC 时间」，JSON 序列化后形如
 * 2026-12-16T06:40:00。若直接按字符串截取显示，会比北京时间早 8 小时。
 *
 * 这里统一把这类时间按 UTC 解析，再按浏览器本地时区格式化输出。
 * 带时区标识（Z 或 +08:00）的字符串按原样交给 Date 解析。
 */

const pad = (n) => String(n).padStart(2, '0')

/**
 * 把 UTC 时间转换为本地时间字符串。
 * @param {string|Date} value 后端返回的时间值
 * @param {boolean} withSeconds 是否显示秒，默认只到分钟
 * @returns {string} YYYY-MM-DD HH:mm[:ss]
 */
export function formatUtcTime(value, withSeconds = false) {
  if (!value) return '—'
  let s = String(value).trim().replace(' ', 'T')
  // 没有时区标识时按 UTC 处理（后端 naive utcnow）
  if (!/(Z|[+-]\d{2}:?\d{2})$/.test(s)) {
    s = `${s}Z`
  }
  const d = new Date(s)
  if (Number.isNaN(d.getTime())) {
    // 解析失败时兜底为原始截取，避免显示 Invalid Date
    return String(value).replace('T', ' ').slice(0, 16)
  }
  const date = `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`
  const time = `${pad(d.getHours())}:${pad(d.getMinutes())}`
  return withSeconds ? `${date} ${time}:${pad(d.getSeconds())}` : `${date} ${time}`
}

export default formatUtcTime
