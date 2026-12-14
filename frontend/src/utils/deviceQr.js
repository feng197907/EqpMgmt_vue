import QRCode from 'qrcode'

/**
 * 设备二维码内容（P2-3）。
 *
 * 共 11 项，顺序与设备详情页「设备详情」页签一致：
 *   CODE / NAME / STATUS / MODEL / LOC / ID / SERIAL / MFR / SUPPLIER /
 *   COMMISSION / WARRANTY
 * 前四项与「设备扫码录入」的解析规则一致，扫码仍可一次填满设备表单；
 * 其余七项仅供扫码后人工查看，解析器会忽略未知键。
 */

const STATUS_LABELS = {
  active: '运行中',
  maintenance: '维护中',
  inactive: '停用',
  retired: '报废',
  debug: '调试',
  standby: '待机',
  repair: '维修',
}

// 键值串以 ; 分隔，值中若出现分隔符会导致后续字段解析错位
const cleanValue = (value) => String(value ?? '').replace(/[;\n\r|]/g, ' ').trim()

const formatDate = (value) => {
  if (!value) return ''
  if (value instanceof Date) {
    return Number.isNaN(value.getTime()) ? '' : value.toISOString().slice(0, 10)
  }
  return String(value).trim().slice(0, 10)
}

export function buildDeviceQrPayload(device = {}) {
  const parts = []
  const add = (key, value) => {
    const text = cleanValue(value)
    if (text) parts.push(`${key}=${text}`)
  }

  add('CODE', device.device_code)
  add('NAME', device.device_name)
  add('STATUS', STATUS_LABELS[device.status] || device.status)
  add('MODEL', device.model)
  add('LOC', device.location)
  add('ID', device.id)
  add('SERIAL', device.serial_no)
  add('MFR', device.manufacturer)
  add('SUPPLIER', device.supplier)
  add('COMMISSION', formatDate(device.commission_date))
  add('WARRANTY', formatDate(device.warranty_until))

  return parts.join(';') || device.device_code || ''
}

/** 生成二维码 PNG dataURL。 */
export async function makeQrDataUrl(text, { size = 320, margin = 1 } = {}) {
  return QRCode.toDataURL(text, {
    errorCorrectionLevel: 'M',
    margin,
    width: size,
    color: { dark: '#000000', light: '#FFFFFF' },
  })
}

/** 下载二维码 PNG（文件名带设备编码，便于现场贴标归档）。 */
export async function downloadQrPng(text, filename, options) {
  const dataUrl = await makeQrDataUrl(text, options)
  const a = document.createElement('a')
  a.href = dataUrl
  a.download = filename
  document.body.appendChild(a)
  a.click()
  document.body.removeChild(a)
}

const escapeHtml = (value) =>
  String(value ?? '').replace(/[&<>"']/g, (ch) => ({
    '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;',
  }[ch]))

/**
 * 批量打印标签：在新窗口渲染 A4 网格标签并调用打印。
 * labels = [{ code, name, location, qr }]（qr 为 dataURL）
 */
export function printDeviceLabels(labels, { columns = 3, title = '设备标签' } = {}) {
  if (!labels.length) return false
  const win = window.open('', '_blank', 'width=900,height=700')
  if (!win) return false

  // 按列数自适应：A4 可用宽度约 194mm（左右各 8mm 页边距）
  const layout = {
    2: { cell: '92mm', qr: 26, code: '12pt', name: '9.5pt' },
    3: { cell: '62mm', qr: 18, code: '10pt', name: '8.5pt' },
    4: { cell: '46mm', qr: 15, code: '9pt', name: '8pt' },
  }
  const { cell, qr, code, name } = layout[columns] || layout[3]
  const cells = labels.map((label) => `
    <div class="label">
      <img src="${label.qr}" alt="${escapeHtml(label.code)}" />
      <div class="meta">
        <div class="code">${escapeHtml(label.code)}</div>
        <div class="name">${escapeHtml(label.name || '')}</div>
        <div class="loc">${escapeHtml(label.location || '')}</div>
      </div>
    </div>`).join('')

  win.document.write(`<!DOCTYPE html><html><head><meta charset="utf-8" />
<title>${escapeHtml(title)}</title>
<style>
  @page { size: A4; margin: 8mm; }
  body { margin: 0; font-family: -apple-system, "Segoe UI", "Microsoft YaHei", sans-serif; }
  .toolbar { padding: 10px 12px; display: flex; gap: 8px; align-items: center; }
  .toolbar button { padding: 6px 14px; border: 1px solid #D0D5DD; background: #fff; border-radius: 6px; cursor: pointer; }
  .toolbar button.primary { background: #2563EB; color: #fff; border-color: #2563EB; }
  .hint { font-size: 12px; color: #667085; }
  .sheet { display: flex; flex-wrap: wrap; gap: 2mm; padding: 0 10px 10px; }
  .label {
    width: ${cell}; height: 26mm; box-sizing: border-box;
    display: flex; align-items: center; gap: 2.5mm; padding: 2mm;
    border: 1px dashed #C7CDD6; border-radius: 2mm; page-break-inside: avoid;
    overflow: hidden;
  }
  .label img { width: ${qr}mm; height: ${qr}mm; flex: 0 0 auto; }
  .meta { min-width: 0; flex: 1 1 auto; }
  .code {
    font-family: "Courier New", monospace; font-size: ${code}; font-weight: 700;
    line-height: 1.25; white-space: nowrap; overflow: hidden; text-overflow: ellipsis;
  }
  .name {
    font-size: ${name}; line-height: 1.3; margin-top: 1mm;
    overflow: hidden; text-overflow: ellipsis; white-space: nowrap;
  }
  .loc { font-size: 8pt; color: #555; line-height: 1.3; margin-top: 0.5mm;
    overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
  @media print {
    .toolbar { display: none; }
    .sheet { padding: 0; gap: 2mm; }
    .label { border: 1px solid #E4E7EC; }
    body { -webkit-print-color-adjust: exact; print-color-adjust: exact; }
  }
</style></head>
<body>
  <div class="toolbar">
    <button class="primary" onclick="window.print()">打印</button>
    <button onclick="window.close()">关闭</button>
    <span class="hint">共 ${labels.length} 张标签，打印建议 A4、缩放 100%、关闭页眉页脚</span>
  </div>
  <div class="sheet">${cells}</div>
</body></html>`)
  win.document.close()
  return true
}
