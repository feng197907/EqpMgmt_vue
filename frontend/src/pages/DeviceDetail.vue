<template>
  <div class="device-detail-page" v-loading="loading">
    <template v-if="device">
      <!-- 返回 -->
      <div class="back-bar">
        <el-button link type="primary" @click="goBack">
          <el-icon style="margin-right:4px;"><ArrowLeft /></el-icon>返回设备列表
        </el-button>
      </div>

      <!-- 顶部：设备概要 -->
      <el-card class="summary-card" shadow="never">
        <div class="summary-top">
          <div class="summary-left">
            <el-tag :type="statusTagType(device.status)" size="small" effect="light" class="status-tag">
              {{ statusLabel(device.status) }}
            </el-tag>
            <h2 class="device-title">{{ device.device_name || device.device_code }}</h2>
            <div class="device-meta">
              <span class="device-code">{{ device.device_code }}</span>
              <span v-if="device.model">
                <el-icon><Box /></el-icon>{{ device.model }}
              </span>
              <span v-if="device.location">
                <el-icon><Location /></el-icon>{{ device.location }}
              </span>
            </div>
          </div>
          <div class="summary-actions">
            <el-button @click="openQr">
              <el-icon style="margin-right:4px;"><Grid /></el-icon>设备二维码
            </el-button>
            <el-button type="primary" @click="goUpload">
              <el-icon style="margin-right:4px;"><Upload /></el-icon>上传文档
            </el-button>
            <el-button @click="goEdit">
              <el-icon style="margin-right:4px;"><Edit /></el-icon>编辑
            </el-button>
          </div>
        </div>
      </el-card>

      <!-- Tab 导航 + 内容 -->
      <el-card class="tabs-card" shadow="never">
        <el-tabs v-model="activeTab" class="detail-tabs" @tab-change="onTabChange">
          <!-- 设备详情（概要） -->
          <el-tab-pane label="设备详情" name="detail">
            <div class="tab-pane-body">
              <el-descriptions :column="isNarrow ? 1 : 3" border size="small" class="info-desc">
                <el-descriptions-item label="设备编码">{{ device.device_code }}</el-descriptions-item>
                <el-descriptions-item label="设备名称">{{ device.device_name || '—' }}</el-descriptions-item>
                <el-descriptions-item label="运行状态">{{ statusLabel(device.status) }}</el-descriptions-item>
                <el-descriptions-item label="型号规格">{{ device.model || '—' }}</el-descriptions-item>
                <el-descriptions-item label="安装位置">{{ device.location || '—' }}</el-descriptions-item>
                <el-descriptions-item label="设备ID">{{ device.id }}</el-descriptions-item>
                <el-descriptions-item label="出厂序列号">{{ device.serial_no || '—' }}</el-descriptions-item>
                <el-descriptions-item label="制造商">{{ device.manufacturer || '—' }}</el-descriptions-item>
                <el-descriptions-item label="供应商">{{ device.supplier || '—' }}</el-descriptions-item>
                <el-descriptions-item label="固定资产编号">{{ device.asset_no || '—' }}</el-descriptions-item>
                <el-descriptions-item label="使用部门">{{ device.department || '—' }}</el-descriptions-item>
                <el-descriptions-item label="产线 / 车间">{{ device.production_line || '—' }}</el-descriptions-item>
                <el-descriptions-item label="关键性分级">{{ device.criticality || '—' }}</el-descriptions-item>
                <el-descriptions-item label="投运日期">{{ device.commission_date || '—' }}</el-descriptions-item>
                <el-descriptions-item label="保修到期">{{ device.warranty_until || '—' }}</el-descriptions-item>
                <el-descriptions-item label="设备责任人">{{ device.owner || '—' }}</el-descriptions-item>
                <el-descriptions-item label="验证状态">{{ device.validation_status || '—' }}</el-descriptions-item>
              </el-descriptions>
            </div>
          </el-tab-pane>

          <!-- 维护计划 -->
          <el-tab-pane label="维护计划" name="maintenance">
            <div class="tab-pane-body">
              <div class="pane-head">
                <span class="pane-title">维护计划</span>
                <el-button size="small" :loading="plansLoading" @click="loadPlans">刷新</el-button>
              </div>
              <el-table :data="plans" stripe size="small" v-loading="plansLoading" empty-text="该设备暂无维护计划">
                <el-table-column prop="id" label="ID" width="64" />
                <el-table-column prop="maintenance_type" label="类型" min-width="130">
                  <template #default="{ row }">{{ maintTypeLabel(row.maintenance_type) }}</template>
                </el-table-column>
                <el-table-column prop="interval_days" label="周期(天)" width="90" />
                <el-table-column prop="next_due_date" label="下次到期" width="120" />
                <el-table-column prop="urgency" label="紧迫度" width="100">
                  <template #default="{ row }">
                    <el-tag :type="urgencyTagType(row.urgency)" size="small">{{ urgencyLabel(row.urgency) }}</el-tag>
                  </template>
                </el-table-column>
                <el-table-column label="状态" width="90">
                  <template #default="{ row }">
                    <el-tag :type="row.is_active ? 'success' : 'info'" size="small">
                      {{ row.is_active ? '启用' : '已停用' }}
                    </el-tag>
                  </template>
                </el-table-column>
              </el-table>
              <div class="pane-foot">
                <el-button link type="primary" @click="goMaintenance">前往维护管理 →</el-button>
              </div>
            </div>
          </el-tab-pane>

          <!-- 维护历史 -->
          <el-tab-pane label="维护历史" name="history">
            <div class="tab-pane-body">
              <div class="pane-head">
                <span class="pane-title">维护历史</span>
                <el-button size="small" :loading="historyLoading" @click="loadHistory">刷新</el-button>
              </div>
              <el-table :data="historyRows" stripe size="small" v-loading="historyLoading" empty-text="该设备暂无维护历史">
                <el-table-column prop="id" label="ID" width="64" />
                <el-table-column prop="maintenance_type" label="类型" width="110">
                  <template #default="{ row }">{{ maintTypeLabel(row.maintenance_type) }}</template>
                </el-table-column>
                <el-table-column prop="content" label="维护内容" min-width="180" show-overflow-tooltip />
                <el-table-column prop="result" label="结果" width="100">
                  <template #default="{ row }">
                    <el-tag :type="resultTagType(row.result)" size="small">{{ resultLabel(row.result) }}</el-tag>
                  </template>
                </el-table-column>
                <el-table-column prop="performed_by" label="执行人" width="110" />
                <el-table-column prop="performed_at" label="执行时间" width="150">
                  <template #default="{ row }">{{ formatTime(row.performed_at) }}</template>
                </el-table-column>
                <el-table-column prop="parts_used" label="使用备件" min-width="120" show-overflow-tooltip />
              </el-table>
            </div>
          </el-tab-pane>

          <!-- 维修记录 -->
          <el-tab-pane label="维修记录" name="repair">
            <div class="tab-pane-body">
              <div class="pane-head">
                <span class="pane-title">维修记录</span>
                <el-button size="small" :loading="repairLoading" @click="loadRepairs">刷新</el-button>
              </div>
              <el-table :data="repairRows" stripe size="small" v-loading="repairLoading" empty-text="该设备暂无维修记录">
                <el-table-column prop="id" label="ID" width="64" />
                <el-table-column prop="content" label="维修内容" min-width="200" show-overflow-tooltip />
                <el-table-column prop="result" label="结果" width="100">
                  <template #default="{ row }">
                    <el-tag :type="resultTagType(row.result)" size="small">{{ resultLabel(row.result) }}</el-tag>
                  </template>
                </el-table-column>
                <el-table-column prop="performed_by" label="维修人" width="110" />
                <el-table-column prop="performed_at" label="维修时间" width="150">
                  <template #default="{ row }">{{ formatTime(row.performed_at) }}</template>
                </el-table-column>
                <el-table-column prop="parts_used" label="使用备件" min-width="120" show-overflow-tooltip />
              </el-table>
            </div>
          </el-tab-pane>

          <!-- 设备时间线（P2-5） -->
          <el-tab-pane label="时间线" name="timeline">
            <div class="tab-pane-body">
              <div class="pane-head">
                <span class="pane-title">设备时间线</span>
                <div class="pane-head-right">
                  <el-select
                    v-model="timelineTypes"
                    multiple
                    collapse-tags
                    clearable
                    placeholder="全部事件"
                    size="small"
                    class="timeline-filter"
                    @change="loadTimeline"
                  >
                    <el-option
                      v-for="(label, key) in timeline.type_labels || {}"
                      :key="key"
                      :label="label"
                      :value="key"
                    />
                  </el-select>
                  <el-button size="small" :loading="timelineLoading" @click="loadTimeline">刷新</el-button>
                </div>
              </div>

              <div v-if="!timelineLoading && !timelineEvents.length" class="timeline-empty">
                暂无事件记录
              </div>

              <el-timeline v-else v-loading="timelineLoading" class="device-timeline">
                <el-timeline-item
                  v-for="event in timelineEvents"
                  :key="`${event.type}-${event.ref_id}-${event.time}`"
                  :timestamp="formatTime(event.time)"
                  :type="timelineDotType(event.type)"
                  placement="top"
                >
                  <div class="timeline-card">
                    <div class="timeline-card__head">
                      <el-tag size="small" effect="plain" :type="timelineDotType(event.type)">
                        {{ event.type_label }}
                      </el-tag>
                      <span class="timeline-card__title">{{ event.title }}</span>
                    </div>
                    <div v-if="event.detail" class="timeline-card__detail">{{ event.detail }}</div>
                    <div class="timeline-card__meta">
                      <span v-if="event.actor">操作人 {{ event.actor }}</span>
                      <span v-if="event.status">状态 {{ event.status }}</span>
                    </div>
                  </div>
                </el-timeline-item>
              </el-timeline>

              <div v-if="timeline.total > timelineEvents.length" class="timeline-more">
                仅显示最近 {{ timelineEvents.length }} 条，共 {{ timeline.total }} 条
              </div>
            </div>
          </el-tab-pane>

          <!-- 可靠性指标（MTBF / MTTR） -->
          <el-tab-pane label="可靠性" name="reliability">
            <div class="tab-pane-body">
              <div class="pane-head">
                <span class="pane-title">可靠性指标</span>
                <div class="pane-head-right">
                  <el-select v-model="relDays" size="small" style="width:110px;" @change="loadReliability">
                    <el-option label="近 30 天" :value="30" />
                    <el-option label="近 90 天" :value="90" />
                    <el-option label="近 180 天" :value="180" />
                    <el-option label="近 365 天" :value="365" />
                  </el-select>
                  <el-button size="small" :loading="relLoading" @click="loadReliability">刷新</el-button>
                </div>
              </div>

              <div class="rel-summary">
                <div class="rel-tile">
                  <span class="rel-value">{{ rel.failure_count ?? 0 }}</span>
                  <span class="rel-label">故障次数</span>
                </div>
                <div class="rel-tile">
                  <span class="rel-value">{{ fmtHours(rel.downtime_hours) }}</span>
                  <span class="rel-label">停机总时长(小时)</span>
                </div>
                <div class="rel-tile">
                  <span class="rel-value">{{ fmtHours(rel.mttr_hours) }}</span>
                  <span class="rel-label">MTTR 平均修复(小时)</span>
                </div>
                <div class="rel-tile">
                  <span class="rel-value">{{ fmtHours(rel.mtbf_hours) }}</span>
                  <span class="rel-label">MTBF 平均无故障(小时)</span>
                </div>
                <div class="rel-tile">
                  <span class="rel-value" :class="availabilityClass(rel.availability)">
                    {{ rel.availability == null ? '—' : rel.availability + '%' }}
                  </span>
                  <span class="rel-label">可用率</span>
                </div>
                <div class="rel-tile">
                  <span class="rel-value">{{ fmtHours(rel.longest_downtime_hours) }}</span>
                  <span class="rel-label">最长单次停机(小时)</span>
                </div>
              </div>

              <p class="rel-note">
                统计窗口：近 {{ relDays }} 天。故障次数 = 窗口内维修记录数；停机时长按登记的「停机开始 → 恢复运行」累加
                （未填恢复时间按当前时间计算）；MTTR = 停机时长 ÷ 停机次数；MTBF =（窗口时长 − 停机时长）÷ 故障次数。
                建议在「维护管理 - 维修记录」中补全停机时间与故障类别，指标才准确。
              </p>

              <el-table
                v-if="relCategoryRows.length"
                :data="relCategoryRows"
                size="small"
                stripe
                class="rel-category-table"
              >
                <el-table-column prop="category" label="故障类别" width="160" />
                <el-table-column prop="count" label="次数" width="100" align="center" />
                <el-table-column label="占比" min-width="200">
                  <template #default="{ row }">
                    <el-progress
                      :percentage="row.percent"
                      :stroke-width="10"
                      :show-text="false"
                    />
                  </template>
                </el-table-column>
              </el-table>
            </div>
          </el-tab-pane>

        </el-tabs>
      </el-card>

      <!-- 设备文档（分类卡片） -->
      <section class="docs-section">
        <div class="docs-section-head">
          <h3>设备文档</h3>
          <span class="docs-total">{{ categories.length }} 个分类 · 共 {{ totalDocs }} 份文档</span>
        </div>

        <div v-if="docsLoading" class="docs-loading">
          <el-icon class="is-loading"><Loading /></el-icon> 正在加载文档…
        </div>

        <div v-else class="category-grid">
          <div
            v-for="cat in categories"
            :key="cat.key"
            class="category-card"
            :class="{ 'is-open': expanded === cat.key }"
          >
            <div class="category-card-head" @click="toggleCategory(cat.key)">
              <div class="category-icon" :class="`category-icon--${cat.icon}`">
                <el-icon><component :is="iconFor(cat.icon)" /></el-icon>
              </div>
              <div class="category-info">
                <div class="category-name">{{ cat.label }}</div>
                <div class="category-count">{{ docsByType[cat.key]?.length || 0 }} 个文档</div>
              </div>
              <el-icon class="category-chevron" :class="{ 'is-open': expanded === cat.key }">
                <ArrowDown />
              </el-icon>
            </div>

            <div v-if="expanded === cat.key" class="category-docs">
              <div v-if="!docsByType[cat.key]?.length" class="category-empty">
                <el-icon :size="28"><Document /></el-icon>
                <span>暂无文档</span>
                <el-button size="small" type="primary" plain @click="openUpload(cat)">
                  上传第一个文档
                </el-button>
              </div>
              <template v-else>
                <div v-for="doc in docsByType[cat.key]" :key="doc.id" class="doc-row">
                  <div class="doc-row-info">
                    <span class="doc-row-name">{{ doc.doc_name }}</span>
                    <span class="doc-row-meta">
                      v{{ doc.version || '1.0' }} · {{ docStatusLabel(doc.status) }}
                      · {{ formatTime(doc.upload_time) }}
                    </span>
                  </div>
                  <div class="doc-row-actions">
                    <el-button size="small" link type="primary" @click="openPreview(doc)">预览</el-button>
                    <el-button size="small" link type="primary" @click="downloadDoc(doc)">
                      <el-icon style="margin-right:3px;"><Download /></el-icon>下载
                    </el-button>
                  </div>
                </div>
                <div class="category-add">
                  <el-button size="small" type="primary" plain @click="openUpload(cat)">
                    <el-icon style="margin-right:3px;"><Upload /></el-icon>上传新版本
                  </el-button>
                </div>
              </template>
            </div>
          </div>
        </div>
      </section>
    </template>

    <el-empty v-else-if="!loading" description="设备不存在或已被删除">
      <el-button type="primary" @click="$router.push('/devices')">返回设备列表</el-button>
    </el-empty>

    <!-- 设备二维码（P2-3） -->
    <el-dialog v-model="qrVisible" title="设备二维码" width="420px" align-center>
      <div v-loading="qrLoading" class="qr-wrap">
        <img v-if="qrDataUrl" :src="qrDataUrl" class="qr-image" alt="设备二维码" />
        <p class="qr-tip">含设备编码、名称、状态、型号、位置、设备ID、出厂序列号、制造商、供应商、投运日期、保修到期共 11 项；扫码录入仍自动填入编码、名称、型号、位置</p>
        <code class="qr-payload">{{ qrPayload }}</code>
      </div>
      <template #footer>
        <el-button @click="copyQrPayload">复制内容</el-button>
        <el-button @click="downloadQr">下载 PNG</el-button>
        <el-button type="primary" @click="qrVisible = false">关闭</el-button>
      </template>
    </el-dialog>

    <!-- 文档在线预览（P2-2） -->
    <DocPreviewDialog
      v-model="previewVisible"
      :doc-id="previewDoc?.id"
      :doc-name="previewDoc?.doc_name"
    />

    <!-- 分类内上传文档：预填设备与文档类型 -->
    <el-dialog
      v-model="uploadVisible"
      :title="`上传文档 - ${uploadForm.typeLabel}`"
      width="520px"
      align-center
      :close-on-click-modal="false"
      class="detail-upload-dialog"
    >
      <el-form :model="uploadForm" label-width="90px">
        <el-form-item label="所属设备">
          <span>{{ device?.device_code }} {{ device?.device_name }}</span>
        </el-form-item>
        <el-form-item label="文档类型">
          <span>{{ uploadForm.typeLabel }}</span>
        </el-form-item>
        <el-form-item label="版本号" required>
          <el-input v-model="uploadForm.version" placeholder="如: 1.0" />
        </el-form-item>
        <el-form-item label="备注">
          <el-input v-model="uploadForm.remarks" type="textarea" :rows="2" />
        </el-form-item>
        <el-form-item label="变更原因">
          <el-input v-model="uploadForm.change_reason" placeholder="上传新版本时说明（可选）" />
        </el-form-item>
        <el-form-item label="选择文件" required>
          <el-upload
            ref="uploadRef"
            v-model:file-list="uploadFiles"
            :auto-upload="false"
            :limit="1"
            :on-exceed="() => ElMessage.warning('每次只能上传一个文件')"
            drag
          >
            <el-icon style="font-size:32px;"><UploadFilled /></el-icon>
            <div style="margin-top:6px;">将文件拖到此处，或点击选择</div>
          </el-upload>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="uploadVisible = false">取消</el-button>
        <el-button type="primary" :loading="uploading" @click="submitUpload">上传</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script>
import { ref, reactive, computed, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import {
  Box, Location, Upload, UploadFilled, Edit, Loading, ArrowDown, Download,
  Document, Tools, Tickets, Reading, Files, ArrowLeft, Grid,
} from '@element-plus/icons-vue'
import api from '../api/auth'
import { getDevice } from '../api/devices'
import { listDocuments, downloadDocument, uploadDocument } from '../api/documents'
import {
  listMaintenancePlans, listMaintenanceHistory, listRepairRecords,
} from '../api/maintenance'
import { getDeviceReliability } from '../api/reliability'
import DocPreviewDialog from '../components/DocPreviewDialog.vue'
import { buildDeviceQrPayload, downloadQrPng, makeQrDataUrl } from '../utils/deviceQr'
import { DOC_CATEGORIES, normalizeDocType, docTypeLabel } from '../utils/docCategories'
import { useMediaQuery } from '../utils/useMediaQuery'

export default {
  name: 'DeviceDetail',
  components: {
    Box, Location, Upload, UploadFilled, Edit, Loading, ArrowDown, Download,
    Document, Tools, Tickets, Reading, Files, ArrowLeft, Grid, DocPreviewDialog,
  },
  setup() {
    const route = useRoute()
    const router = useRouter()
    const deviceId = Number(route.params.id)
    // 窄屏下设备信息表改为单列，避免值与标签被挤成一字一行
    const isNarrow = useMediaQuery('(max-width: 640px)')

    const device = ref(null)
    const loading = ref(false)
    const docsLoading = ref(false)
    const allDocs = ref([])
    const expanded = ref('')
    const activeTab = ref('detail')

    // ── 维护 / 维修 Tab 数据 ────────────────────────────────
    const plans = ref([])
    const plansLoading = ref(false)
    const historyRows = ref([])
    const historyLoading = ref(false)
    const repairRows = ref([])
    const repairLoading = ref(false)
    // ── 可靠性（MTBF / MTTR） ──────────────────────────────
    const rel = ref({})
    const relDays = ref(180)
    const relLoading = ref(false)
    const tabLoaded = ref({ detail: true })

    const categories = DOC_CATEGORIES

    const docsByType = computed(() => {
      const grouped = {}
      for (const doc of allDocs.value) {
        const key = normalizeDocType(doc.doc_type)
        if (!grouped[key]) grouped[key] = []
        grouped[key].push(doc)
      }
      return grouped
    })
    const totalDocs = computed(() => allDocs.value.length)

    const statusLabels = {
      active: '运行中', maintenance: '维护中', inactive: '停用', retired: '报废',
      debug: '调试', standby: '待机', repair: '维修',
    }
    const statusLabel = (s) => statusLabels[s] || s || '—'
    const statusTagType = (s) => ({
      active: 'success', maintenance: 'warning', repair: 'danger',
      inactive: 'info', retired: 'info', debug: 'primary', standby: 'info',
    }[s] || 'info')

    const docStatusLabel = (s) => ({
      active: '已生效', draft: '草稿', pending: '待审批', archived: '已归档',
    }[s] || s || '—')

    const formatTime = (v) => {
      if (!v) return '—'
      const t = String(v).replace('T', ' ')
      return t.length >= 16 ? t.slice(0, 16) : t
    }

    // 维护 / 维修字段的中文映射（与维护管理页保持一致）
    const maintTypeLabel = (t) =>
      ({ calibration: '校准', preventive: '预防性维护', corrective: '故障维修', inspection: '定期检查' }[t] || t || '—')
    const urgencyLabel = (u) =>
      ({ success: '正常', warning: '即将到期', danger: '已过期', info: '临近到期' }[u] || u || '—')
    const urgencyTagType = (u) =>
      ({ success: 'success', warning: 'warning', danger: 'danger', info: 'info' }[u] || 'info')
    const resultLabel = (r) =>
      ({ qualified: '合格', pending: '待处理', unqualified: '不合格', fixed: '已修复' }[r] || r || '—')
    const resultTagType = (r) =>
      ({ qualified: 'success', fixed: 'success', pending: 'warning', unqualified: 'danger' }[r] || 'info')

    const loadPlans = async () => {
      plansLoading.value = true
      try {
        plans.value = await listMaintenancePlans(deviceId)
      } catch (e) {
        plans.value = []
      } finally {
        plansLoading.value = false
      }
    }
    const loadHistory = async () => {
      historyLoading.value = true
      try {
        historyRows.value = await listMaintenanceHistory(deviceId)
      } catch (e) {
        historyRows.value = []
      } finally {
        historyLoading.value = false
      }
    }
    const loadRepairs = async () => {
      repairLoading.value = true
      try {
        repairRows.value = await listRepairRecords(deviceId)
      } catch (e) {
        repairRows.value = []
      } finally {
        repairLoading.value = false
      }
    }

    // 可靠性指标：小时数保留 1 位小数，无数据显示 "—"
    const fmtHours = (v) => (v == null ? '—' : Number(v).toFixed(1))
    const availabilityClass = (v) => {
      if (v == null) return ''
      if (v < 95) return 'rel-danger'
      if (v < 98.5) return 'rel-warning'
      return 'rel-ok'
    }
    const relCategoryRows = computed(() => {
      const map = rel.value?.fault_categories || {}
      const total = Object.values(map).reduce((a, b) => a + b, 0)
      return Object.entries(map)
        .sort((a, b) => b[1] - a[1])
        .map(([category, count]) => ({
          category,
          count,
          percent: total ? Math.round((count / total) * 1000) / 10 : 0,
        }))
    })
    const loadReliability = async () => {
      relLoading.value = true
      try {
        rel.value = await getDeviceReliability(deviceId, { days: relDays.value })
      } catch (e) {
        rel.value = {}
        ElMessage.error('加载可靠性指标失败')
      } finally {
        relLoading.value = false
      }
    }
    // 惰性取 loader，避免 const 声明顺序导致的 TDZ 引用错误
    const loaderFor = (name) => ({
      maintenance: loadPlans, history: loadHistory, repair: loadRepairs,
      reliability: loadReliability, timeline: loadTimeline,
    }[name])
    const onTabChange = (name) => {
      const loader = loaderFor(name)
      if (!tabLoaded.value[name] && loader) {
        loader()
        tabLoaded.value[name] = true
      }
    }

    const iconFor = (icon) => ({
      history: Document, doc: Document, edit: Edit, tool: Tools,
      drawing: Files, book: Reading, cert: Tickets,
    }[icon] || Document)

    const toggleCategory = (key) => {
      expanded.value = expanded.value === key ? '' : key
    }

    // ── 设备二维码（P2-3） ──────────────────────────────────
    const qrVisible = ref(false)
    const qrLoading = ref(false)
    const qrDataUrl = ref('')
    const qrPayload = computed(() => buildDeviceQrPayload(device.value || {}))

    const openQr = async () => {
      qrVisible.value = true
      qrLoading.value = true
      try {
        qrDataUrl.value = await makeQrDataUrl(qrPayload.value, { size: 360 })
      } catch (e) {
        qrDataUrl.value = ''
        ElMessage.error('二维码生成失败')
      } finally {
        qrLoading.value = false
      }
    }
    const copyQrPayload = async () => {
      try {
        await navigator.clipboard.writeText(qrPayload.value)
        ElMessage.success('二维码内容已复制')
      } catch (e) {
        ElMessage.warning('浏览器不支持自动复制，请手动选择内容')
      }
    }
    const downloadQr = async () => {
      try {
        await downloadQrPng(
          qrPayload.value,
          `设备二维码-${device.value?.device_code || deviceId}.png`,
          { size: 720 },
        )
      } catch (e) {
        ElMessage.error('下载失败')
      }
    }

    // ── 设备时间线（P2-5） ──────────────────────────────────
    const timeline = ref({ events: [], counts: {}, type_labels: {} })
    const timelineEvents = computed(() => timeline.value.events || [])
    const timelineLoading = ref(false)
    const timelineTypes = ref([])
    const timelineDotType = (type) => ({
      document: 'primary', maintenance: 'success', repair: 'danger',
      calibration: 'warning', work_order: 'primary', status_change: 'warning',
      signature: 'info',
    }[type] || 'info')
    const loadTimeline = async () => {
      timelineLoading.value = true
      try {
        const params = { limit: 200 }
        if (timelineTypes.value.length) params.types = timelineTypes.value.join(',')
        const res = await api.get(`/api/v1/devices/${deviceId}/timeline`, { params })
        timeline.value = res.data || {}
      } catch (e) {
        timeline.value = { events: [], counts: {}, type_labels: {} }
        ElMessage.error('加载设备时间线失败')
      } finally {
        timelineLoading.value = false
      }
    }

    // ── 文档在线预览（P2-2） ────────────────────────────────
    const previewVisible = ref(false)
    const previewDoc = ref(null)
    const openPreview = (doc) => {
      previewDoc.value = doc
      previewVisible.value = true
    }

    const downloadDoc = async (doc) => {
      try {
        await downloadDocument(doc.id, doc.doc_name)
      } catch (e) {
        ElMessage.error('下载失败，请稍后重试')
      }
    }

    // ── 分类内上传 ────────────────────────────────────────
    const uploadVisible = ref(false)
    const uploading = ref(false)
    const uploadRef = ref(null)
    const uploadFiles = ref([])
    const uploadForm = reactive({ typeKey: '', typeLabel: '', version: '1.0', remarks: '', change_reason: '' })

    const openUpload = (cat) => {
      uploadForm.typeKey = cat.key
      uploadForm.typeLabel = cat.label
      uploadForm.version = '1.0'
      uploadForm.remarks = ''
      uploadForm.change_reason = ''
      uploadFiles.value = []
      uploadVisible.value = true
    }

    const submitUpload = async () => {
      const file = uploadFiles.value.find((f) => f && f.raw)
      if (!file) {
        ElMessage.warning('请选择文件')
        return
      }
      if (!uploadForm.version) {
        ElMessage.warning('请填写版本号')
        return
      }
      uploading.value = true
      try {
        const fd = new FormData()
        fd.append('device_id', deviceId)
        fd.append('doc_type', uploadForm.typeKey)
        fd.append('version', uploadForm.version)
        fd.append('remarks', uploadForm.remarks)
        fd.append('change_reason', uploadForm.change_reason)
        fd.append('file', file.raw)
        await uploadDocument(fd)
        ElMessage.success('上传成功')
        uploadVisible.value = false
        await loadDocs()
      } catch (e) {
        ElMessage.error(e?.response?.data?.detail || '上传失败，请重试')
      } finally {
        uploading.value = false
      }
    }

    const goUpload = () => {
      router.push({ path: '/documents/upload', query: { device_id: deviceId } })
    }
    const goEdit = () => {
      router.push({ path: '/devices', query: { edit: deviceId } })
    }
    const goBack = () => {
      router.push('/devices')
    }
    const goMaintenance = () => {
      router.push({ path: '/maintenance', query: { device_id: deviceId } })
    }

    const load = async () => {
      loading.value = true
      try {
        device.value = await getDevice(deviceId)
      } catch (e) {
        device.value = null
      } finally {
        loading.value = false
      }
    }

    const loadDocs = async () => {
      docsLoading.value = true
      try {
        allDocs.value = await listDocuments({ device_id: deviceId })
      } catch (e) {
        allDocs.value = []
        ElMessage.error('加载设备文档失败')
      } finally {
        docsLoading.value = false
      }
    }

    onMounted(() => {
      load()
      loadDocs()
      // 支持从维护管理页直接跳到某个 Tab（如 /devices/12?tab=reliability）
      const tab = String(route.query.tab || '')
      const days = Number(route.query.days || 0)
      if ([30, 90, 180, 365].includes(days)) relDays.value = days
      if (tab && tab !== 'detail' && loaderFor(tab)) {
        activeTab.value = tab
        onTabChange(tab)
      }
    })

    return {
      device, loading, docsLoading, allDocs, expanded, activeTab, isNarrow,
      plans, plansLoading, historyRows, historyLoading, repairRows, repairLoading,
      categories, docsByType, totalDocs,
      uploadVisible, uploading, uploadRef, uploadFiles, uploadForm,
      statusLabel, statusTagType, docStatusLabel, formatTime,
      rel, relDays, relLoading, relCategoryRows, fmtHours, availabilityClass, loadReliability,
      maintTypeLabel, urgencyLabel, urgencyTagType, resultLabel, resultTagType,
      docTypeLabel, iconFor, toggleCategory, downloadDoc,
      loadPlans, loadHistory, loadRepairs, onTabChange,
      openUpload, submitUpload, goUpload, goEdit, goBack, goMaintenance,
      previewVisible, previewDoc, openPreview,
      qrVisible, qrLoading, qrDataUrl, qrPayload, openQr, copyQrPayload, downloadQr,
      timeline, timelineEvents, timelineLoading, timelineTypes, timelineDotType, loadTimeline,
    }
  },
}
</script>

<style scoped>
.device-detail-page { padding: 4px 0; }

.back-bar { margin-bottom: 10px; }
.back-bar .el-button { padding: 4px 0; font-size: 13px; }

.summary-card { margin-bottom: 14px; }
.summary-top {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  gap: 16px;
  flex-wrap: wrap;
}
.summary-left { min-width: 0; }
.status-tag { margin-bottom: 10px; }
.device-title {
  margin: 0 0 10px;
  font-size: 22px;
  font-weight: 650;
  color: var(--el-text-color-primary);
}
.device-meta {
  display: flex;
  align-items: center;
  gap: 18px;
  flex-wrap: wrap;
  color: var(--el-text-color-secondary);
  font-size: 13px;
}
.device-meta > span { display: inline-flex; align-items: center; gap: 4px; }
.device-code {
  font-family: 'Courier New', monospace;
  color: var(--el-color-primary);
  background: var(--el-color-primary-light-9);
  padding: 2px 7px;
  border-radius: 4px;
  font-weight: 600;
}
.summary-actions { display: flex; gap: 8px; flex-shrink: 0; }

.tabs-card { margin-bottom: 14px; }
:deep(.detail-tabs .el-tabs__header) { margin: 0 0 12px; }
:deep(.detail-tabs .el-tabs__nav-wrap::after) { display: none; }
:deep(.detail-tabs .el-tabs__item) { height: 42px; }
.tab-pane-body { min-height: 120px; }
.pane-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
  margin: 2px 0 10px;
}
/* 标题不参与收缩：否则窄屏下会被右侧筛选器挤成一字一行 */
.pane-title {
  flex: 0 0 auto;
  white-space: nowrap;
  font-size: 14px;
  font-weight: 600;
  color: var(--el-text-color-primary);
}
.pane-head-right { display: flex; align-items: center; gap: 10px; min-width: 0; }
.timeline-filter { width: 240px; }
.pane-foot { margin-top: 10px; text-align: right; }
.info-desc { margin: 2px 0 4px; }

/* 可靠性指标（MTBF / MTTR） */
.rel-summary {
  display: grid;
  grid-template-columns: repeat(6, 1fr);
  gap: 10px;
  margin-bottom: 10px;
}
.rel-tile {
  display: flex;
  flex-direction: column;
  gap: 3px;
  padding: 10px 12px;
  background: var(--el-fill-color-lighter, #F9FAFB);
  border: 1px solid var(--el-border-color-lighter, #EAECF0);
  border-radius: 8px;
}
.rel-value { font-size: 20px; font-weight: 700; color: var(--el-text-color-primary); }
.rel-label { font-size: 12px; color: var(--el-text-color-secondary, #667085); }
.rel-danger { color: #B42318; }
.rel-warning { color: #B54708; }
.rel-ok { color: #067647; }
.rel-note {
  margin: 0 0 12px;
  font-size: 12px;
  line-height: 1.6;
  color: var(--el-text-color-secondary, #667085);
}
.rel-category-table { max-width: 560px; }

.doc-row-actions { display: flex; align-items: center; gap: 10px; flex-shrink: 0; }

/* 设备时间线（P2-5） */
.device-timeline {
  padding: 4px 6px 0;
  max-height: 620px;
  overflow: auto;
}
.timeline-card {
  border: 1px solid #EAECF0;
  border-radius: 8px;
  padding: 10px 12px;
  background: #fff;
}
.timeline-card__head { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; }
.timeline-card__title { font-size: 13.5px; font-weight: 600; color: #101828; }
.timeline-card__detail { margin-top: 4px; font-size: 12.5px; color: #475467; line-height: 1.6; }
.timeline-card__meta {
  margin-top: 6px;
  display: flex;
  gap: 14px;
  font-size: 12px;
  color: #98A2B3;
}
.timeline-empty {
  padding: 40px;
  text-align: center;
  font-size: 13px;
  color: #98A2B3;
}
.timeline-more { margin-top: 10px; font-size: 12px; color: #98A2B3; text-align: center; }

/* 设备二维码（P2-3） */
.qr-wrap { display: flex; flex-direction: column; align-items: center; gap: 10px; }
.qr-image { width: 260px; height: 260px; border: 1px solid #EAECF0; border-radius: 8px; }
.qr-tip { margin: 0; font-size: 12.5px; color: #667085; text-align: center; line-height: 1.6; }
.qr-payload {
  display: block;
  width: 100%;
  padding: 8px 10px;
  background: #F9FAFB;
  border: 1px solid #EAECF0;
  border-radius: 6px;
  font-family: 'Courier New', monospace;
  font-size: 12px;
  color: #344054;
  word-break: break-all;
}

@media (max-width: 1100px) {
  .rel-summary { grid-template-columns: repeat(3, 1fr); }
}
@media (max-width: 640px) {
  .rel-summary { grid-template-columns: repeat(2, 1fr); }
  .pane-head { flex-wrap: wrap; row-gap: 8px; }
  .pane-head-right { width: 100%; flex-wrap: wrap; }
  .timeline-filter { width: 100%; flex: 1 1 160px; }
}

.docs-section-head {
  display: flex;
  align-items: baseline;
  justify-content: space-between;
  margin: 4px 2px 14px;
}
.docs-section-head h3 {
  margin: 0;
  font-size: 15px;
  font-weight: 650;
  color: var(--el-text-color-primary);
}
.docs-total { font-size: 12px; color: var(--el-text-color-secondary); }
.docs-loading {
  display: flex;
  align-items: center;
  gap: 6px;
  color: var(--el-text-color-secondary);
  padding: 24px 0;
  justify-content: center;
}

.category-grid {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 12px;
}
.category-card {
  border: 1px solid var(--el-border-color-lighter);
  border-radius: 8px;
  background: #fff;
  overflow: hidden;
  transition: border-color 0.15s, box-shadow 0.15s;
}
.category-card:hover { border-color: var(--el-color-primary-light-5); }
.category-card.is-open {
  border-color: var(--el-border-color);
  box-shadow: 0 2px 10px rgba(0, 0, 0, 0.04);
  background: #fafbfc;
}
.category-card-head {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 14px;
  cursor: pointer;
  user-select: none;
}
.category-icon {
  width: 36px;
  height: 36px;
  flex-shrink: 0;
  display: flex;
  align-items: center;
  justify-content: center;
  border-radius: 7px;
  background: #eef2ff;
  color: #4f6ef7;
  font-size: 18px;
}
.category-icon--edit { background: #fff7ed; color: #ea580c; }
.category-icon--tool { background: #f0fdf4; color: #16a34a; }
.category-icon--drawing { background: #f5f3ff; color: #7c3aed; }
.category-icon--book { background: #eff6ff; color: #2563eb; }
.category-icon--cert { background: #ecfdf5; color: #059669; }
.category-info { min-width: 0; flex: 1; }
.category-name {
  font-size: 13.5px;
  font-weight: 600;
  color: var(--el-text-color-primary);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}
.category-count { font-size: 12px; color: var(--el-text-color-secondary); margin-top: 3px; }
.category-chevron {
  color: var(--el-text-color-placeholder);
  transition: transform 0.2s;
  flex-shrink: 0;
}
.category-chevron.is-open { transform: rotate(180deg); }

.category-docs { border-top: 1px solid var(--el-border-color-lighter); padding: 6px 0; }
.category-empty {
  padding: 18px 14px;
  font-size: 12px;
  color: var(--el-text-color-placeholder);
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 8px;
  text-align: center;
}
.category-add {
  padding: 4px 14px 10px;
  display: flex;
  justify-content: center;
}
.doc-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  padding: 8px 14px;
}
.doc-row:hover { background: #f8fafc; }
.doc-row-info { min-width: 0; display: flex; flex-direction: column; gap: 3px; }
.doc-row-name {
  font-size: 12.5px;
  color: var(--el-text-color-primary);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}
.doc-row-meta { font-size: 11px; color: var(--el-text-color-secondary); }

@media (max-width: 1200px) { .category-grid { grid-template-columns: repeat(3, minmax(0, 1fr)); } }
@media (max-width: 900px)  { .category-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); } }
@media (max-width: 640px)  {
  .category-grid { grid-template-columns: 1fr; }
  .device-title { font-size: 19px; }
  .summary-actions { width: 100%; }
  .summary-actions .el-button { flex: 1; }
}
</style>
