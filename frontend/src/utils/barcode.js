/**
 * 设备码内容解析。
 *
 * 兼容三类标签内容，扫码枪与摄像头扫码共用同一套规则：
 *   1. JSON：{"device_code":"HPLC-001","device_name":"液相色谱仪",...}
 *   2. 键值串：CODE=HPLC-001;NAME=液相色谱仪;MODEL=1260;LOC=理化室
 *      分隔符支持 ; | 换行；键名同时兼容中英文简写
 *   3. 纯值串：HPLC-001|液相色谱仪|1260|理化室（四段按固定顺序）
 *   4. 设备信息页网址：https://host/device/CODE（二维码扫码，提取末尾编码）
 *   5. 其它纯文本：整串当作设备编码
 *
 * 一维条码容量有限，建议只放设备编码（纯文本），由人工补全其余字段。
 */

const FIELD_KEYS = {
  device_code: ['device_code', 'devicecode', 'code', 'sn', '设备编码', '编码', '编号'],
  device_name: ['device_name', 'devicename', 'name', '设备名称', '名称'],
  model: ['model', 'spec', '型号', '规格', '型号规格'],
  location: ['location', 'loc', 'place', '位置', '存放位置'],
}

const FIELD_ORDER = ['device_code', 'device_name', 'model', 'location']
const MAX_LEN = 255

function normalizeKey(raw) {
  return String(raw).trim().toLowerCase()
    .replace(/^\s*[^\p{L}\p{N}]+|[^\p{L}\p{N}]\s*$/gu, '')
    .replace(/[\s_-]/g, '')
}

function pickField(rawKey) {
  const key = normalizeKey(rawKey)
  for (const [field, aliases] of Object.entries(FIELD_KEYS)) {
    if (aliases.some((alias) => normalizeKey(alias) === key)) return field
  }
  return null
}

function cleanValue(value) {
  const text = String(value ?? '').trim()
  return text.length > MAX_LEN ? text.slice(0, MAX_LEN) : text
}

/**
 * @param {string} raw 扫码得到的原始文本
 * @returns {{raw: string, matched: boolean, fields: Record<string,string>}}
 */
export function parseDeviceBarcode(raw) {
  const text = String(raw ?? '').trim()
  if (!text) return { raw: '', matched: false, fields: {} }

  // 0. 设备信息页网址（二维码内容）：/device/<编码>
  //    提取路径末尾的编码，其余字段由人工/查库补全。
  if (/^https?:\/\//i.test(text)) {
    try {
      const url = new URL(text)
      const m = url.pathname.match(/\/device\/([^/]+)\/?$/)
      if (m) {
        let code = m[1]
        try { code = decodeURIComponent(code) } catch { /* 保留原值 */ }
        return { raw: text, matched: true, fields: { device_code: cleanValue(code) } }
      }
    } catch {
      // 非法 URL，继续按普通文本解析
    }
  }

  // 后续字符串规则使用的文本：剥掉一对花括号（兼容手写坏 JSON）
  let candidate = text
  const wrapped = text.startsWith('{') && text.endsWith('}')

  // 1. JSON 对象
  if (wrapped) {
    try {
      const obj = JSON.parse(text)
      if (obj && typeof obj === 'object' && !Array.isArray(obj)) {
        const fields = {}
        for (const [k, v] of Object.entries(obj)) {
          const field = pickField(k)
          if (field) fields[field] = cleanValue(v)
        }
        if (Object.keys(fields).length) {
          return { raw: text, matched: true, fields }
        }
      }
    } catch {
      candidate = text.slice(1, -1).trim() // 不是合法 JSON，按键值串继续
    }
  }

  // 2. 键值串：CODE=xxx;NAME=yyy ...
  if (/[=：:]/.test(candidate)) {
    const parts = candidate.split(/[;\n|]/).map((s) => s.trim()).filter(Boolean)
    const fields = {}
    for (const part of parts) {
      const match = part.match(/^([^=：:]+?)\s*[=：:]\s*(.*)$/)
      if (!match) continue
      const field = pickField(match[1])
      if (field) fields[field] = cleanValue(match[2])
    }
    if (Object.keys(fields).length) {
      return { raw: text, matched: true, fields }
    }
  }

  // 3. 纯值串：编码|名称|型号|位置（四段，或只有编码）
  if (text.includes('|')) {
    const parts = text.split('|').map((s) => s.trim()).filter(Boolean)
    if (parts.length >= 2 && parts.length <= FIELD_ORDER.length) {
      const fields = {}
      FIELD_ORDER.slice(0, parts.length).forEach((field, i) => {
        fields[field] = cleanValue(parts[i])
      })
      return { raw: text, matched: true, fields }
    }
  }

  // 4. 纯文本 → 设备编码
  return { raw: text, matched: false, fields: { device_code: cleanValue(text) } }
}

/** 供界面提示用的标签内容示例 */
export const BARCODE_EXAMPLES = {
  multi: 'CODE=HPLC-001;NAME=液相色谱仪;MODEL=1260;LOC=理化室',
  simple: 'HPLC-001',
}
