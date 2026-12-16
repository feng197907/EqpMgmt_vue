<template>
  <div class="documents-page">
    <!-- 页面头 -->
    <div class="page-header">
      <div class="page-header-left">
        <h1 class="page-title">文档管理</h1>
        <p class="page-subtitle">共 <strong>{{ total }}</strong> 份文档</p>
      </div>
      <div class="page-header-right">
        <el-button @click="$router.push('/approvals')">
          <el-icon style="margin-right:4px;"><Check /></el-icon>审批任务
        </el-button>
        <el-button :loading="zipLoading" :disabled="!filteredDocs.length" @click="downloadAll">
          <el-icon style="margin-right:4px;"><Download /></el-icon>下载全部
        </el-button>
        <el-button :loading="exporting" @click="exportExcel">
          导出 Excel
        </el-button>
        <el-button type="primary" @click="$router.push('/documents/upload')">
          <el-icon style="margin-right:4px;"><Upload /></el-icon>上传文档
        </el-button>
      </div>
    </div>

    <!-- 筛选栏 -->
    <div class="filter-bar">
      <div class="filter-bar-left">
        <el-input
          v-model="filters.q"
          class="filter-search"
          placeholder="搜索文档名称"
          clearable
          :prefix-icon="Search"
          @keyup.enter="applyFilters"
          @clear="applyFilters"
        />
        <el-select v-model="filters.type" class="filter-select" placeholder="文档类型" clearable @change="applyFilters">
          <el-option v-for="c in DOC_CATEGORIES" :key="c.key" :label="c.label" :value="c.key" />
        </el-select>
        <el-select
          v-model="filters.device_id"
          class="filter-select filter-device"
          placeholder="所属设备"
          clearable
          filterable
          @change="applyFilters"
        >
          <el-option
            v-for="dev in devices"
            :key="dev.id"
            :label="`${dev.device_code} ${dev.device_name || ''}`.trim()"
            :value="dev.id"
          />
        </el-select>
        <el-button type="primary" @click="applyFilters">查询</el-button>
      </div>
      <div class="filter-bar-right">
        <el-button @click="load">
          <el-icon><Refresh /></el-icon>
        </el-button>
      </div>
    </div>

    <!-- 文档表格 -->
    <el-card :body-style="{ padding: 0 }">
      <el-table
        :data="docs"
        v-loading="loading"
        header-cell-class-name="table-header-cell"
        row-class-name="table-row"
      >
        <template #empty>
          <div class="table-empty">
            <div class="table-empty__icon">
              <el-icon><Document /></el-icon>
            </div>
            <p class="table-empty__title">文档库还是空的</p>
            <p class="table-empty__desc">上传手册、校准记录或证书，提交后按审批流程流转</p>
            <el-button type="primary" @click="$router.push('/documents/upload')">上传文档</el-button>
          </div>
        </template>
        <el-table-column prop="id" label="ID" width="72" align="center">
          <template #default="{ row }">
            <span class="row-id">#{{ row.id }}</span>
          </template>
        </el-table-column>
        <el-table-column prop="doc_name" label="文档名称" min-width="200">
          <template #default="{ row }">
            <span class="doc-name">{{ row.doc_name }}</span>
          </template>
        </el-table-column>
        <el-table-column prop="doc_type" label="类型" width="110" align="center">
          <template #default="{ row }">
            <span class="type-badge" :class="`type-badge--${row.doc_type}`">
              {{ docTypeLabel(row.doc_type) }}
            </span>
          </template>
        </el-table-column>
        <el-table-column prop="version" label="版本" width="80" align="center">
          <template #default="{ row }">
            <span class="version-tag">v{{ row.version || '1.0' }}</span>
          </template>
        </el-table-column>
        <el-table-column prop="status" label="状态" width="100" align="center">
          <template #default="{ row }">
            <span class="status-badge" :class="`status-badge--${statusClass(row.status)}`">
              {{ statusLabel(row.status) }}
            </span>
          </template>
        </el-table-column>
        <el-table-column prop="uploaded_by" label="上传者" width="120" />
        <el-table-column prop="upload_time" label="上传时间" width="160">
          <template #default="{ row }">
            <span class="row-meta">{{ formatTime(row.upload_time) }}</span>
          </template>
        </el-table-column>
        <el-table-column label="下次复审" width="120" align="center">
          <template #default="{ row }">
            <span v-if="row.next_review_date" :class="reviewClass(row.next_review_date)">
              {{ row.next_review_date }}
            </span>
            <span v-else class="row-meta">—</span>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="410" fixed="right" align="center">
          <template #default="{ row }">
            <div class="action-btn-group">
              <el-button size="small" type="primary" plain @click="openPreview(row)" style="padding:4px 8px;">
                预览
              </el-button>
              <el-button size="small" @click="downloadDoc(row.id, row.doc_name)" style="padding:4px 8px;">
                下载
              </el-button>
              <el-button size="small" type="info" plain @click="openVersions(row)" style="padding:4px 8px;">
                版本历史
              </el-button>
              <el-button
                size="small"
                type="warning"
                plain
                :disabled="row.status !== 'draft'"
                @click="submitApproval(row.id)"
                style="padding:4px 8px;"
              >
                提交审批
              </el-button>
              <el-button
                size="small"
                type="success"
                plain
                v-if="row.status === 'active' || row.status === 'archived'"
                @click="openReview(row)"
                style="padding:4px 8px;"
              >
                复审
              </el-button>
              <el-button
                v-if="isAdmin"
                size="small"
                type="danger"
                plain
                @click="del(row.id)"
                style="padding:4px 8px;"
              >
                删除
              </el-button>
            </div>
          </template>
        </el-table-column>
      </el-table>

      <!-- 分页（P2-1） -->
      <div v-if="total > pageSize" class="pagination-bar">
        <el-pagination
          v-model:current-page="page"
          v-model:page-size="pageSize"
          :total="total"
          :page-sizes="[20, 50, 100]"
          layout="total, sizes, prev, pager, next, jumper"
          background
          @current-change="load"
          @size-change="onSizeChange"
        />
      </div>
    </el-card>

    <!-- 版本历史弹窗 -->
    <el-dialog v-model="versionDialogVisible" title="文档版本历史" width="760px">
      <p style="margin-top:0;color:#909399;">
        文档：{{ currentDoc?.doc_name }} — 依据 GMP 要求，历史版本不可修改，可下载追溯。
      </p>
      <el-table :data="versions" stripe v-loading="versionsLoading" size="small" empty-text="暂无历史版本">
        <el-table-column prop="version" label="版本" width="90">
          <template #default="{ row }">
            <el-tag :type="row.is_current ? 'success' : 'info'" size="small">v{{ row.version }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="uploaded_by" label="上传人" width="120" />
        <el-table-column prop="upload_time" label="上传时间" width="150">
          <template #default="{ row }">{{ formatTime(row.upload_time) }}</template>
        </el-table-column>
        <el-table-column prop="change_reason" label="变更原因" min-width="160" show-overflow-tooltip />
        <el-table-column label="操作" width="90">
          <template #default="{ row }">
            <el-button link type="primary" @click="downloadVersion(row)">下载</el-button>
          </template>
        </el-table-column>
      </el-table>
    </el-dialog>

    <!-- 文档复审 -->
    <el-dialog v-model="reviewVisible" title="文档复审" width="480px" :close-on-click-modal="false">
      <div class="review-doc-name">
        {{ reviewDoc?.doc_name }}
        <span class="version-tag">v{{ reviewDoc?.version }}</span>
      </div>
      <el-form label-position="top" class="review-form">
        <el-form-item label="复审周期（天）">
          <el-input-number v-model="reviewForm.cycle_days" :min="0" :step="30" style="width:180px;" />
          <span class="review-tip">填 0 表示不纳入定期复审</span>
        </el-form-item>
        <el-form-item label="复审结论 / 备注">
          <el-input
            v-model="reviewForm.remark"
            type="textarea"
            :rows="3"
            placeholder="例如：内容无变更，继续有效；或说明需要修订的内容"
          />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="reviewVisible = false">取消</el-button>
        <el-button type="primary" :loading="reviewSaving" @click="submitReview">确认复审</el-button>
      </template>
    </el-dialog>

    <!-- 在线预览（P2-2） -->
    <DocPreviewDialog
      v-model="previewVisible"
      :doc-id="previewDoc?.id"
      :doc-name="previewDoc?.doc_name"
    />
  </div>
</template>

<script>
import { computed, ref, onMounted, watch } from 'vue'
import { useRoute } from 'vue-router'
import { Upload, Check, Search, Refresh, Document, Download } from '@element-plus/icons-vue'
import DocPreviewDialog from '../components/DocPreviewDialog.vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import {
  listDocuments, downloadDocument, downloadDocumentsZip, exportDocuments,
  submitDocument, deleteDocument,
  listDocumentVersions, downloadDocumentVersion, reviewDocument
} from '../api/documents'
import { listDevices } from '../api/devices'
import { DOC_CATEGORIES } from '../utils/docCategories'
import { currentRole } from '../utils/permissions'
import {
  documentStatusLabel as statusLabel,
  documentTypeLabel as docTypeLabel,
} from '../utils/fieldLabels'

export default {
  name: 'DocumentsPage',
  components: { Upload, Check, Search, Refresh, Document, Download, DocPreviewDialog },
  setup() {
    const route = useRoute()
    // 删除文档仅管理员可用（与后端 require_admin 保持一致）
    const isAdmin = computed(() => currentRole() === 'admin')
    const docs = ref([])
    const devices = ref([])
    const loading = ref(false)
    const zipLoading = ref(false)
    // 导出 Excel（P2-6）
    const exporting = ref(false)
    const exportExcel = async () => {
      exporting.value = true
      try {
        const params = {}
        if (filters.value.q) params.q = filters.value.q
        if (filters.value.type) params.doc_type = filters.value.type
        if (filters.value.device_id) params.device_id = filters.value.device_id
        await exportDocuments(params)
        ElMessage.success('导出成功，已按当前筛选条件生成 Excel')
      } catch (e) {
        ElMessage.error('导出失败，请稍后重试')
      } finally {
        exporting.value = false
      }
    }
    const filters = ref({ q: String(route.query.q || ''), type: '', device_id: '' })
    // 分页（P2-1）
    const page = ref(1)
    const pageSize = ref(20)
    const total = ref(0)
    const versionDialogVisible = ref(false)
    const versions = ref([])
    const versionsLoading = ref(false)
    const currentDoc = ref(null)

    // ── 文档复审（P1-8） ────────────────────────────────────
    const reviewVisible = ref(false)
    const reviewDoc = ref(null)
    const reviewSaving = ref(false)
    const reviewForm = ref({ cycle_days: 365, remark: '' })

    const openReview = (row) => {
      reviewDoc.value = row
      reviewForm.value = {
        cycle_days: row.review_cycle_days ?? 365,
        remark: '',
      }
      reviewVisible.value = true
    }

    const submitReview = async () => {
      reviewSaving.value = true
      try {
        await reviewDocument(reviewDoc.value.id, {
          cycle_days: reviewForm.value.cycle_days || 0,
          remark: reviewForm.value.remark || null,
        })
        ElMessage.success('复审已记录，下次复审日期已更新')
        reviewVisible.value = false
        await load()
      } catch (e) {
        ElMessage.error(e.response?.data?.detail || '复审失败，请重试')
      } finally {
        reviewSaving.value = false
      }
    }

    const reviewClass = (value) => {
      if (!value) return ''
      const today = new Date()
      today.setHours(0, 0, 0, 0)
      const due = new Date(value)
      if (Number.isNaN(due.getTime())) return ''
      const diff = Math.round((due - today) / 86400000)
      if (diff < 0) return 'review-overdue'
      if (diff <= 30) return 'review-soon'
      return 'row-meta'
    }

    // ── 在线预览（P2-2） ────────────────────────────────────
    const previewVisible = ref(false)
    const previewDoc = ref(null)
    const openPreview = (row) => {
      previewDoc.value = row
      previewVisible.value = true
    }

    const load = async () => {
      loading.value = true
      try {
        const params = { page: page.value, page_size: pageSize.value }
        if (filters.value.q) params.q = filters.value.q
        if (filters.value.type) params.doc_type = filters.value.type
        if (filters.value.device_id) params.device_id = filters.value.device_id
        const data = await listDocuments(params)
        docs.value = Array.isArray(data) ? data : (data.items || [])
        total.value = Array.isArray(data) ? data.length : (data.total || 0)
        if (!docs.value.length && page.value > 1) {
          page.value -= 1
          await load()
        }
      } catch (e) {
        console.error('加载文档失败', e)
      } finally {
        loading.value = false
      }
    }

    const loadDevices = async () => {
      try {
        devices.value = await listDevices()
      } catch (e) {
        devices.value = []
      }
    }

    // 下载全部：按当前筛选条件打包成以设备命名的 zip
    const downloadAll = async () => {
      if (!docs.value.length) return
      const dev = devices.value.find((d) => d.id === filters.value.device_id)
      const target = dev ? `「${dev.device_name || dev.device_code}」` : '当前筛选结果'
      try {
        await ElMessageBox.confirm(
          `将当前筛选出的 ${docs.value.length} 份文档打包下载，目标：${target}。确认继续？`,
          '下载全部',
          { type: 'info', confirmButtonText: '开始下载', cancelButtonText: '取消' },
        )
      } catch (e) { return }
      zipLoading.value = true
      try {
        const params = {}
        if (filters.value.q) params.q = filters.value.q
        if (filters.value.type) params.doc_type = filters.value.type
        if (filters.value.device_id) params.device_id = filters.value.device_id
        await downloadDocumentsZip(params)
        ElMessage.success('已开始下载文档压缩包')
      } catch (e) {
        const detail = e?.response?.data?.detail
        ElMessage.error(typeof detail === 'string' ? detail : '打包下载失败，请稍后重试')
      } finally {
        zipLoading.value = false
      }
    }

    const downloadDoc = async (id, filename) => {
      try {
        await downloadDocument(id, filename)
      } catch (e) {
        ElMessage.error('下载失败，请稍后重试')
      }
    }

    const submitApproval = async (id) => {
      try {
        await ElMessageBox.confirm('确认提交该文档进行审批？', '提交审批', { type: 'warning' })
        await submitDocument(id)
        ElMessage.success('已提交审批')
        await load()
      } catch (e) { /* cancelled */ }
    }

    const del = async (id) => {
      try {
        await ElMessageBox.confirm('确认删除该文档？此操作不可恢复。', '删除确认', {
          type: 'warning',
          confirmButtonText: '确认删除',
          cancelButtonText: '取消',
        })
      } catch (e) {
        return // 用户取消
      }
      try {
        await deleteDocument(id)
        ElMessage.success('文档已删除')
        await load()
      } catch (e) {
        const detail = e?.response?.data?.detail
        ElMessage.error(typeof detail === 'string' ? detail : (e?.message || '删除失败'))
      }
    }

    const statusClass = (status) => {
      const map = { active: 'active', draft: 'inactive', pending: 'warning', archived: 'inactive' }
      return map[status] || 'inactive'
    }

    // 后端返回 ISO 时间（2026-12-08T14:10:00），列表只显示到分钟
    const formatTime = (v) => {
      if (!v) return '—'
      const t = String(v).replace('T', ' ')
      return t.length >= 16 ? t.slice(0, 16) : t
    }
    // 版本历史
    const openVersions = async (doc) => {
      currentDoc.value = doc
      versionDialogVisible.value = true
      versionsLoading.value = true
      try {
        versions.value = await listDocumentVersions(doc.id)
      } catch (e) {
        ElMessage.error('加载版本历史失败')
      } finally {
        versionsLoading.value = false
      }
    }

    const downloadVersion = async (row) => {
      try {
        await downloadDocumentVersion(row.id, row.doc_name)
      } catch (e) {
        ElMessage.error('历史版本下载失败')
      }
    }

    const applyFilters = () => {
      page.value = 1
      load()
    }
    const onSizeChange = () => {
      page.value = 1
      load()
    }
    const filteredDocs = docs  // 列表即当前筛选结果

    // 从提醒中心带 doc=<id>&q=<名称> 跳转时，定位并打开该文档预览
    const applyDocFocus = async () => {
      const docParam = route.query.doc
      if (docParam == null || docParam === '') return
      const wantedId = Number(docParam)
      if (!Number.isFinite(wantedId)) return
      // 同步名称筛选：组件复用时（连续点击不同文档提醒）不会重新 mount
      if (route.query.q != null) filters.value.q = String(route.query.q)
      // 名称筛选生效后再按 ID 命中；若列表仍没有（分页靠后），重新查询一次
      let target = docs.value.find((d) => d.id === wantedId)
      if (!target && filters.value.q) {
        page.value = 1
        await load()
        target = docs.value.find((d) => d.id === wantedId)
      }
      if (target) {
        openPreview(target)
      } else {
        ElMessage.warning('未找到该文档，可能已被删除或不在当前可访问范围')
      }
    }

    onMounted(async () => {
      await load()
      loadDevices()
      await applyDocFocus()
    })

    watch(
      () => route.query.doc,
      async () => {
        await applyDocFocus()
      },
    )

    return {
      isAdmin,
      docs, devices, loading, zipLoading, exporting, exportExcel, filters, Search, filteredDocs,
      DOC_CATEGORIES,
      page, pageSize, total, onSizeChange,
      previewVisible, previewDoc, openPreview,
      versionDialogVisible, versions, versionsLoading, currentDoc,
      applyFilters, load, downloadDoc, downloadAll, submitApproval, del,
      openVersions, downloadVersion,
      reviewVisible, reviewDoc, reviewSaving, reviewForm,
      openReview, submitReview, reviewClass,
      statusClass, statusLabel, docTypeLabel, formatTime
    }
  },
}
</script>

<style scoped>
.action-btn-group :deep(.el-button + .el-button) {
  margin-left: 0;
}
.review-doc-name {
  font-size: 14px;
  color: #101828;
  font-weight: 500;
  margin-bottom: 14px;
  display: flex;
  align-items: center;
  gap: 8px;
}
.review-tip {
  margin-left: 10px;
  font-size: 12px;
  color: #98A2B3;
}
.review-overdue {
  color: #B42318;
  font-weight: 600;
}
.review-soon {
  color: #B54708;
  font-weight: 500;
}

.filter-bar-left {
  display: flex;
  align-items: center;
  gap: 10px;
  flex-wrap: wrap;
}
.filter-device { width: 240px; }
.filter-bar-right {
  display: flex;
  align-items: center;
  gap: 8px;
}

.row-id {
  font-size: 12px;
  color: var(--el-text-color-secondary);
}

.doc-name {
  font-size: 14px;
  font-weight: 500;
  color: var(--el-text-color-primary);
}

.type-badge {
  padding: 2px 8px;
  border-radius: 4px;
  font-size: 12px;
  font-weight: 500;
}
.type-badge--manual      { background: #dbeafe; color: #1d4ed8; }
.type-badge--calibration { background: #fef3c7; color: #92400e; }
.type-badge--certificate { background: #d1fae5; color: #065f46; }

.version-tag {
  font-size: 12px;
  color: var(--el-text-color-secondary);
  background: var(--el-fill-color);
  padding: 1px 6px;
  border-radius: 4px;
  font-family: monospace;
}

.row-meta {
  font-size: 13px;
  color: var(--el-text-color-secondary);
}

:deep(.table-header-cell) {
  background: #f8fafc !important;
  font-size: 11.5px !important;
  font-weight: 600 !important;
  text-transform: uppercase;
  letter-spacing: 0.5px;
  color: var(--el-text-color-secondary) !important;
}

:deep(.table-row:hover > td) {
  background: #f0f7ff !important;
}

/* 分页条（P2-1） */
.pagination-bar {
  display: flex;
  justify-content: flex-end;
  padding: 12px 16px;
  border-top: 1px solid #F4F5F7;
}
</style>
