<template>
  <el-dialog
    :model-value="modelValue"
    :title="title"
    width="900px"
    top="6vh"
    destroy-on-close
    class="doc-preview-dialog"
    @update:model-value="updateVisible"
    @closed="cleanup"
  >
    <div v-loading="loading" class="preview-body">
      <div v-if="error" class="preview-error">
        <el-icon :size="30"><Document /></el-icon>
        <p>{{ error }}</p>
      </div>
      <template v-else>
        <iframe
          v-if="preview.kind === 'pdf'"
          :src="preview.url"
          class="preview-frame"
          title="PDF 预览"
        />
        <div v-else-if="preview.kind === 'image'" class="preview-image-wrap">
          <img :src="preview.url" class="preview-image" :alt="docName || '图片预览'" />
        </div>
        <pre v-else-if="preview.kind === 'text'" class="preview-text">{{ preview.text }}</pre>
        <div v-else-if="preview.kind === 'other'" class="preview-error">
          <p>该格式无法在页面内预览</p>
          <el-button type="primary" plain size="small" @click="downloadIt">下载后查看</el-button>
        </div>
      </template>
    </div>
    <template #footer>
      <span class="preview-foot-meta">{{ docName }}</span>
      <el-button @click="updateVisible(false)">关闭</el-button>
      <el-button type="primary" plain :disabled="!docId" @click="downloadIt">下载</el-button>
    </template>
  </el-dialog>
</template>

<script>
import { computed, ref, watch } from 'vue'
import { Document } from '@element-plus/icons-vue'
import { fetchDocumentPreview, downloadDocument } from '../api/documents'

/**
 * 文档在线预览（P2-2）：PDF 用 iframe，图片用 img，纯文本用 pre，
 * 其余格式提示下载查看。关闭时释放 blob URL，避免内存泄漏。
 */
export default {
  name: 'DocPreviewDialog',
  components: { Document },
  props: {
    modelValue: { type: Boolean, default: false },
    docId: { type: [Number, String], default: null },
    docName: { type: String, default: '' },
  },
  emits: ['update:modelValue'],
  setup(props, { emit }) {
    const loading = ref(false)
    const error = ref('')
    const preview = ref({ kind: '', url: '', text: '' })

    const title = computed(() => (props.docName ? `预览：${props.docName}` : '文档预览'))

    const updateVisible = (v) => emit('update:modelValue', v)

    const revoke = () => {
      if (preview.value.url) URL.revokeObjectURL(preview.value.url)
      preview.value = { kind: '', url: '', text: '' }
    }

    const cleanup = () => {
      revoke()
      error.value = ''
    }

    const loadPreview = async (id) => {
      error.value = ''
      loading.value = true
      revoke()
      try {
        preview.value = await fetchDocumentPreview(id)
      } catch (e) {
        const detail = e?.response?.data?.detail
        // blob 响应下 detail 可能以 Blob 形式返回，尽量还原可读信息
        let message = '预览失败，请下载后查看'
        if (typeof detail === 'string') message = detail
        else if (detail instanceof Blob) {
          try { message = JSON.parse(await detail.text())?.detail || message } catch { /* ignore */ }
        }
        error.value = message
      } finally {
        loading.value = false
      }
    }

    const downloadIt = async () => {
      if (!props.docId) return
      try {
        await downloadDocument(props.docId, props.docName)
      } catch (e) {
        error.value = '下载失败，请稍后重试'
      }
    }

    watch(
      () => [props.modelValue, props.docId],
      ([visible, id]) => {
        if (visible && id) loadPreview(id)
        if (!visible) cleanup()
      },
      { immediate: true },
    )

    return { loading, error, preview, title, cleanup, downloadIt, updateVisible }
  },
}
</script>

<style scoped>
.preview-body {
  min-height: 320px;
  max-height: 72vh;
  overflow: auto;
}
.preview-frame {
  width: 100%;
  height: 68vh;
  border: 1px solid #EAECF0;
  border-radius: 8px;
}
.preview-image-wrap {
  display: flex;
  justify-content: center;
  padding: 6px;
  background: #F9FAFB;
  border-radius: 8px;
}
.preview-image {
  max-width: 100%;
  max-height: 68vh;
  object-fit: contain;
}
.preview-text {
  margin: 0;
  padding: 14px;
  background: #F9FAFB;
  border: 1px solid #EAECF0;
  border-radius: 8px;
  font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
  font-size: 12.5px;
  line-height: 1.7;
  white-space: pre-wrap;
  word-break: break-word;
  color: #344054;
}
.preview-error {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 10px;
  min-height: 280px;
  color: #667085;
  font-size: 13px;
}
.preview-foot-meta {
  float: left;
  font-size: 12px;
  color: #98A2B3;
  line-height: 32px;
  max-width: 60%;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
</style>
