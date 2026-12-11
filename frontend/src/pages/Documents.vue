<template>
  <div class="documents-page">
    <!-- 页面头 -->
    <div class="page-header">
      <div class="page-header-left">
        <h1 class="page-title">文档管理</h1>
        <p class="page-subtitle">共 <strong>{{ docs.length }}</strong> 份文档</p>
      </div>
      <div class="page-header-right">
        <el-button @click="$router.push('/approvals')">
          <el-icon style="margin-right:4px;"><Check /></el-icon>审批任务
        </el-button>
        <el-button :loading="zipLoading" :disabled="!filteredDocs.length" @click="downloadAll">
          <el-icon style="margin-right:4px;"><Download /></el-icon>下载全部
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
          <el-option label="手册" value="manual" />
          <el-option label="校准记录" value="calibration" />
          <el-option label="证书" value="certificate" />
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
        <el-table-column label="操作" width="220" fixed="right" align="center">
          <template #default="{ row }">
            <div class="action-btn-group">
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
              <el-button size="small" type="danger" plain @click="del(row.id)" style="padding:4px 8px;">
                删除
              </el-button>
            </div>
          </template>
        </el-table-column>
      </el-table>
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
  </div>
</template>

<script>
import { ref, onMounted } from 'vue'
import { Upload, Check, Search, Refresh, Document, Download } from '@element-plus/icons-vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import {
  listDocuments, downloadDocument, downloadDocumentsZip,
  submitDocument, deleteDocument,
  listDocumentVersions, downloadDocumentVersion
} from '../api/documents'
import { listDevices } from '../api/devices'

export default {
  name: 'DocumentsPage',
  components: { Upload, Check, Search, Refresh, Document, Download },
  setup() {
    const docs = ref([])
    const devices = ref([])
    const loading = ref(false)
    const zipLoading = ref(false)
    const filters = ref({ q: '', type: '', device_id: '' })
    const versionDialogVisible = ref(false)
    const versions = ref([])
    const versionsLoading = ref(false)
    const currentDoc = ref(null)

    const load = async () => {
      loading.value = true
      try {
        const params = {}
        if (filters.value.q) params.q = filters.value.q
        if (filters.value.type) params.doc_type = filters.value.type
        if (filters.value.device_id) params.device_id = filters.value.device_id
        docs.value = await listDocuments(params)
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
        await deleteDocument(id)
        ElMessage.success('文档已删除')
        await load()
      } catch (e) { /* cancelled */ }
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
    const statusLabel = (status) => {
      const map = { active: '已生效', draft: '草稿', pending: '待审批', archived: '已归档' }
      return map[status] || status
    }

    const docTypeLabel = (type) => {
      const map = { manual: '手册', calibration: '校准', certificate: '证书' }
      return map[type] || type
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

    const applyFilters = () => load()
    const filteredDocs = docs  // 列表即当前筛选结果
    onMounted(() => {
      load()
      loadDevices()
    })

    return {
      docs, devices, loading, zipLoading, filters, Search, filteredDocs,
      versionDialogVisible, versions, versionsLoading, currentDoc,
      applyFilters, load, downloadDoc, downloadAll, submitApproval, del,
      openVersions, downloadVersion,
      statusClass, statusLabel, docTypeLabel, formatTime
    }
  },
}
</script>

<style scoped>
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
</style>
