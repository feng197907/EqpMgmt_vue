// 设备文档分类 —— GMP 常见的 12 类。
// key 为库里 doc_type 存储值，label 为界面显示名。
// 兼容历史数据里已有的 manual / calibration / certificate。
export const DOC_CATEGORIES = [
  { key: 'device_history', label: '设备履历表', icon: 'history' },
  { key: 'urs',           label: 'URS',        icon: 'doc' },
  { key: 'dq',            label: 'DQ报告',     icon: 'doc' },
  { key: 'iq',            label: 'IQ报告',     icon: 'doc' },
  { key: 'oq',            label: 'OQ报告',     icon: 'doc' },
  { key: 'pq',            label: 'PQ报告',     icon: 'doc' },
  { key: 'calibration',   label: '校准记录',   icon: 'edit' },
  { key: 'maintenance',   label: '维护记录',   icon: 'tool' },
  { key: 'deviation',     label: '偏差报告',   icon: 'doc' },
  { key: 'change',        label: '变更记录',   icon: 'doc' },
  { key: 'drawing',       label: '图纸',       icon: 'drawing' },
  { key: 'manual',        label: '手册',       icon: 'book' },
  // 系统历史数据里已有 certificate（证书），保留一类避免文档无处归类
  { key: 'certificate',   label: '证书',       icon: 'cert' },
  // 兜底：任何未识别的 doc_type 都归到这里，保证文档不会“消失”
  { key: 'other',         label: '其他',       icon: 'doc' },
]

// 历史/别名归一：上传页或旧数据可能写入这些值，统一归类到上面的 key
const ALIASES = {
  '设备履历表': 'device_history',
  '设备履历': 'device_history',
  '校准': 'calibration',
  '校准记录': 'calibration',
  '维护': 'maintenance',
  '维护记录': 'maintenance',
  '偏差': 'deviation',
  '偏差报告': 'deviation',
  '变更': 'change',
  '变更记录': 'change',
  '图纸': 'drawing',
  '手册': 'manual',
}

const KEY_SET = new Set(DOC_CATEGORIES.map((c) => c.key))

// 把任意 doc_type 原始值归一到一个已知分类 key；未知值原样返回，
// 由调用方决定如何处理（详情页会放进“其他”分组）。
export const normalizeDocType = (raw) => {
  if (!raw) return 'other'
  const v = String(raw).trim()
  if (KEY_SET.has(v)) return v
  if (ALIASES[v]) return ALIASES[v]
  // 未知类型统一归入“其他”，避免生成不在分类卡片里的孤儿分组
  return 'other'
}

export const docTypeLabel = (raw) => {
  const key = normalizeDocType(raw)
  const found = DOC_CATEGORIES.find((c) => c.key === key)
  if (found) return found.label
  return raw || '其他'
}

export const docTypeIcon = (raw) => {
  const key = normalizeDocType(raw)
  return DOC_CATEGORIES.find((c) => c.key === key)?.icon || 'doc'
}
