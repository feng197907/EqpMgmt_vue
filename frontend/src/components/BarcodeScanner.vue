<template>
  <el-dialog
    class="scan-dialog"
    :model-value="modelValue"
    title="摄像头扫码"
    width="560px"
    align-center
    destroy-on-close
    @update:model-value="close"
    @opened="start"
    @closed="stop"
  >
    <div class="scan-shell">
      <video ref="videoEl" class="scan-video" muted playsinline autoplay></video>
      <div class="scan-frame" aria-hidden="true">
        <span class="corner tl"></span>
        <span class="corner tr"></span>
        <span class="corner bl"></span>
        <span class="corner br"></span>
        <span class="scan-line"></span>
      </div>
      <div class="scan-hint" aria-hidden="true">将条码放入框内 · 对准后稍停 1 秒</div>
      <div v-if="error" class="scan-error">{{ error }}</div>
    </div>

    <p class="scan-tip">
      摄像头扫条形码时，请对准条纹并保持稳定约 1 秒；识别成功会自动填入表单。
      一维码容量有限，建议只编码设备编号（如 CODE=HPLC-001），也可直接用下方输入框粘贴。
    </p>

    <div class="manual-row">
      <el-select v-if="devices.length > 1" v-model="selectedDevice" size="small" style="width: 170px"
                 @change="switchCamera">
        <el-option v-for="d in devices" :key="d.deviceId" :label="d.label || '摄像头'"
                   :value="d.deviceId" />
      </el-select>
      <el-input v-model="manualText" size="small" placeholder="摄像头不可用？粘贴或手动输入码内容"
                clearable @keyup.enter="submitManual" />
      <el-button size="small" type="primary" @click="submitManual">填入</el-button>
    </div>
  </el-dialog>
</template>

<script>
import { nextTick, onBeforeUnmount, ref, watch } from 'vue'

// ZXing 体积较大，只在真正打开扫码窗时按需加载，不拖慢设备列表首屏
let reader = null
const loadReader = async () => {
  if (reader) return reader
  const { BrowserMultiFormatReader, BarcodeFormat } = await import('@zxing/browser')
  reader = new BrowserMultiFormatReader(undefined, {
    // 默认 500ms 才解一帧，手机一扫而过会漏掉清晰帧；120ms 灵敏度约为 4 倍
    delayBetweenScanAttempts: 120,
    delayBetweenScanSuccess: 800,
  })
  // 限定常用格式并让一维码优先，减少每帧无效尝试与误判
  reader.possibleFormats = [
    BarcodeFormat.CODE_128,
    BarcodeFormat.CODE_39,
    BarcodeFormat.EAN_13,
    BarcodeFormat.EAN_8,
    BarcodeFormat.UPC_A,
    BarcodeFormat.UPC_E,
    BarcodeFormat.ITF,
    BarcodeFormat.CODABAR,
    BarcodeFormat.QR_CODE,
  ]
  return reader
}

export default {
  name: 'BarcodeScanner',
  props: {
    modelValue: { type: Boolean, default: false },
  },
  emits: ['update:modelValue', 'decode'],
  setup(props, { emit }) {
    const warn = (msg) => console.warn('[BarcodeScanner]', msg)
    const videoEl = ref(null)
    const devices = ref([])
    const selectedDevice = ref('')
    const manualText = ref('')
    const error = ref('')
    let controls = null

    const clean = () => {
      if (controls) {
        try { controls.stop() } catch { /* 已停止 */ }
        controls = null
      }
    }

    const readableError = (e) => {
      const name = e?.name || ''
      if (name === 'NotAllowedError' || name === 'PermissionDeniedError') {
        return '摄像头权限被拒绝。请在浏览器地址栏允许摄像头权限后重试，或直接在下方手动输入码内容。'
      }
      if (name === 'NotFoundError' || name === 'DevicesNotFoundError') {
        return '没有找到摄像头。可改用扫码枪，或在下方手动输入码内容。'
      }
      if (!window.isSecureContext) {
        return '摄像头需要 HTTPS 或 localhost 环境。当前不是安全上下文，请在下方手动输入码内容。'
      }
      return `摄像头启动失败：${e?.message || '未知错误'}。可在下方手动输入码内容。`
    }

    const start = async () => {
      clean()
      error.value = ''
      await nextTick()
      if (!videoEl.value) return
      try {
        const scanner = await loadReader()

        const onResult = (result) => {
          if (!result) return
          const text = result.getText()
          if (!text) return
          emit('decode', text)
          clean()
          close(false)
        }

        // 高分辨率能显著提升一维码条纹辨识度；ideal 为软约束，不支持时浏览器自动回退
        const hdConstraints = {
          facingMode: { ideal: 'environment' },
          width: { ideal: 1920 },
          height: { ideal: 1080 },
        }
        if (selectedDevice.value) {
          hdConstraints.deviceId = { exact: selectedDevice.value }
        }

        try {
          controls = await scanner.decodeFromConstraints(
            { video: hdConstraints, audio: false },
            videoEl.value,
            onResult,
          )
        } catch (e) {
          // 部分机型对分辨率约束敏感，降级为默认约束再试一次
          warn('高分辨率摄像头约束不可用，已降级')
          controls = await scanner.decodeFromConstraints(
            { video: selectedDevice.value ? { deviceId: { exact: selectedDevice.value } } : { facingMode: 'environment' }, audio: false },
            videoEl.value,
            onResult,
          )
        }

        // 仅列出设备供手动切换，不自动锁定 devices[0]——手机上它常是前置/低清摄像头
        const list = await scanner.constructor.listVideoInputDevices()
        devices.value = list || []
      } catch (e) {
        error.value = readableError(e)
      }
    }

    const stop = () => {
      clean()
    }

    const switchCamera = async () => {
      if (props.modelValue) await start()
    }

    const close = (open) => emit('update:modelValue', open)

    const submitManual = () => {
      const text = manualText.value.trim()
      if (!text) return
      emit('decode', text)
      manualText.value = ''
      close(false)
    }

    watch(() => props.modelValue, (open) => {
      if (!open) clean()
    })

    onBeforeUnmount(clean)

    return {
      videoEl, devices, selectedDevice, manualText, error,
      start, stop, switchCamera, submitManual, close,
    }
  },
}
</script>

<style scoped>
.scan-shell {
  position: relative;
  width: 100%;
  aspect-ratio: 16 / 9;
  min-height: 240px;
  border-radius: 10px;
  overflow: hidden;
  background: #0a0d14;
}
.scan-video {
  width: 100%;
  height: 100%;
  object-fit: cover;
  display: block;
}
.scan-frame {
  position: absolute;
  inset: 14% 18%;
  border: 1px solid rgba(108, 140, 255, 0.55);
  border-radius: 8px;
  pointer-events: none;
}
.corner {
  position: absolute;
  width: 22px;
  height: 22px;
  border: 3px solid #6c8cff;
}
.tl { top: -2px; left: -2px; border-right: 0; border-bottom: 0; border-radius: 6px 0 0 0; }
.tr { top: -2px; right: -2px; border-left: 0; border-bottom: 0; border-radius: 0 6px 0 0; }
.bl { bottom: -2px; left: -2px; border-right: 0; border-top: 0; border-radius: 0 0 0 6px; }
.br { bottom: -2px; right: -2px; border-left: 0; border-top: 0; border-radius: 0 0 6px 0; }
.scan-line {
  position: absolute;
  left: 6%;
  right: 6%;
  top: 0;
  height: 2px;
  background: linear-gradient(90deg, transparent, #22d3ee, transparent);
  box-shadow: 0 0 10px #22d3ee;
  animation: scan-sweep 2.4s ease-in-out infinite;
}
@keyframes scan-sweep {
  0%, 100% { top: 4%; }
  50% { top: 92%; }
}
.scan-hint {
  position: absolute;
  left: 0;
  right: 0;
  bottom: 16px;
  text-align: center;
  color: #e8eaf0;
  font-size: 12px;
  text-shadow: 0 1px 4px rgba(0, 0, 0, 0.9);
  pointer-events: none;
}
.scan-error {
  position: absolute;
  left: 12px;
  right: 12px;
  bottom: 12px;
  padding: 10px 12px;
  border-radius: 8px;
  background: rgba(245, 108, 108, 0.94);
  color: #fff;
  font-size: 13px;
  line-height: 1.5;
}
.scan-tip {
  margin: 10px 0 12px;
  color: #909399;
  font-size: 12px;
  line-height: 1.6;
}
.manual-row {
  display: flex;
  gap: 8px;
  align-items: center;
}
.manual-row :deep(.el-input) { flex: 1; }

@media (prefers-reduced-motion: reduce) {
  .scan-line { animation: none; top: 50%; }
}
</style>

<!-- 弹窗 teleport 到 body，scoped 样式不生效，这里单独写全局规则 -->
<style>
@media (max-width: 640px) {
  .scan-dialog.el-dialog {
    width: calc(100vw - 24px) !important;
    margin: 12px auto !important;
  }
  .scan-dialog .manual-row {
    flex-wrap: wrap;
  }
  .scan-dialog .manual-row .el-input {
    flex-basis: 100%;
  }
}
</style>
