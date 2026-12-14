import QRCode from 'qrcode'

/**
 * 设备二维码内容（P2-3）。
 *
 * 微信已屏蔽纯文本静态二维码的展示（尤其含中文），因此二维码改为编码一个
 * 「设备信息展示页」网址：微信扫码会打开网页，免登录展示设备铭牌信息。
 *
 * 网址用当前访问地址（window.location.origin）自动拼出，无需手工配置；
 * 若前端单独部署在其它域名，可用 VITE_PUBLIC_BASE 覆盖。
 * URL 末端带设备编码，供系统内「扫码录入」解析后自动填入编码。
 */

/** 二维码指向的站点根地址：优先显式配置，否则用当前页面来源。 */
function siteOrigin() {
  const configured = (import.meta.env.VITE_PUBLIC_BASE || '').trim()
  if (configured) return configured.replace(/\/+$/, '')
  if (typeof window !== 'undefined' && window.location?.origin) {
    return window.location.origin
  }
  return ''
}

/** 设备信息展示页网址（微信扫码打开），末端带编码供扫码录入解析。 */
export function buildDeviceQrUrl(device = {}) {
  const code = String(device.device_code ?? '').trim()
  if (!code) return ''
  const origin = siteOrigin()
  // 指向展示页路由（history 模式，nginx/vite 均已配置 SPA 回退）
  return `${origin}/device/${encodeURIComponent(code)}`
}

/**
 * 兼容旧调用：返回二维码实际编码内容（现在是网址）。
 * 保留此函数名以免破坏既有引用；扫码录入解析见 utils/barcode.js。
 */
export function buildDeviceQrPayload(device = {}) {
  return buildDeviceQrUrl(device)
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
