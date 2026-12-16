<template>
  <div>
    <div class="page-header">
      <div class="page-header-left">
        <h1 class="page-title">提醒中心</h1>
        <p class="page-subtitle">
          校准到期、维护到期与待办事项集中展示（共 {{ summary.total || 0 }} 项）
        </p>
      </div>
      <div class="page-header-right">
        <el-button @click="load" :loading="loading">
          <el-icon><Refresh /></el-icon> 刷新
        </el-button>
      </div>
    </div>

    <!-- 概览：合成为一块，避免六个白块并排显得零碎 -->
    <div class="summary-panel">
      <div class="summary-item">
        <span class="summary-item__value">{{ summary.calibration_count || 0 }}</span>
        <span class="summary-item__label">校准到期</span>
      </div>
      <div class="summary-item">
        <span class="summary-item__value">{{ summary.maintenance_count || 0 }}</span>
        <span class="summary-item__label">维护到期</span>
      </div>
      <div class="summary-item">
        <span class="summary-item__value">{{ summary.approvals_count || 0 }}</span>
        <span class="summary-item__label">待审批</span>
      </div>
      <div class="summary-item">
        <span class="summary-item__value">{{ summary.borrowed_count || 0 }}</span>
        <span class="summary-item__label">借阅中</span>
      </div>
      <div class="summary-item">
        <span class="summary-item__value">{{ summary.spare_alerts_count || 0 }}</span>
        <span class="summary-item__label">备件预警</span>
      </div>
      <div class="summary-item">
        <span class="summary-item__value">{{ summary.device_changes_count || 0 }}</span>
        <span class="summary-item__label">待变更</span>
      </div>
      <div class="summary-item">
        <span class="summary-item__value">{{ summary.reviews_count || 0 }}</span>
        <span class="summary-item__label">待复审</span>
      </div>
    </div>

    <!-- 校准 / 维护到期 -->
    <el-row :gutter="16">
      <el-col :xs="24" :lg="12">
        <el-card style="margin-bottom:16px;">
          <template #header><strong>校准到期提醒</strong></template>
          <el-table :data="reminders.calibration" stripe size="small" empty-text="暂无校准到期提醒" style="cursor:pointer;" @row-click="(row) => openDetail(row, 'calibration')">
            <el-table-column prop="device_code" label="设备编码" width="118" class-name="col-code" />
            <el-table-column prop="device_name" label="设备名称" min-width="80" show-overflow-tooltip />
            <el-table-column prop="title" label="来源" width="78" show-overflow-tooltip />
            <el-table-column prop="due_date" label="到期日" width="104" />
            <el-table-column label="状态" width="104">
              <template #default="{ row }">
                <el-tag :type="severityType(row.severity)" size="small">{{ row.label }}</el-tag>
              </template>
            </el-table-column>
            <el-table-column label="对应对象" width="96">
              <template #default="{ row }">
                <el-button v-if="makeLink(row, 'calibration')" link type="primary" size="small" @click.stop="goTo(makeLink(row, 'calibration'))">
                  {{ makeLink(row, 'calibration').label }} →
                </el-button>
                <span v-else>—</span>
              </template>
            </el-table-column>
          </el-table>
        </el-card>
      </el-col>

      <el-col :xs="24" :lg="12">
        <el-card style="margin-bottom:16px;">
          <template #header><strong>维护到期提醒（7 日内）</strong></template>
          <el-table :data="reminders.maintenance" stripe size="small" empty-text="暂无维护到期提醒" style="cursor:pointer;" @row-click="(row) => openDetail(row, 'maintenance')">
            <el-table-column prop="device_code" label="设备编码" width="118" class-name="col-code" />
            <el-table-column prop="device_name" label="设备名称" min-width="80" show-overflow-tooltip />
            <el-table-column prop="maintenance_type" label="类型" width="96" class-name="col-type">
              <template #default="{ row }">{{ maintTypeLabel(row.maintenance_type) }}</template>
            </el-table-column>
            <el-table-column prop="due_date" label="到期日" width="104" />
            <el-table-column label="状态" width="104">
              <template #default="{ row }">
                <el-tag :type="severityType(row.severity)" size="small">{{ row.label }}</el-tag>
              </template>
            </el-table-column>
            <el-table-column label="对应对象" width="96">
              <template #default="{ row }">
                <el-button v-if="makeLink(row, 'maintenance')" link type="primary" size="small" @click.stop="goTo(makeLink(row, 'maintenance'))">
                  {{ makeLink(row, 'maintenance').label }} →
                </el-button>
                <span v-else>—</span>
              </template>
            </el-table-column>
          </el-table>
        </el-card>
      </el-col>
    </el-row>

    <!-- 文档定期复审 -->
    <el-card style="margin-bottom:16px;">
      <template #header><strong>文档待复审（60 日内）</strong></template>
      <el-table :data="reminders.reviews" stripe size="small" empty-text="暂无待复审文档" style="cursor:pointer;" @row-click="(row) => openDetail(row, 'reviews')">
        <el-table-column prop="device_code" label="设备编码" width="118" class-name="col-code" />
        <el-table-column prop="device_name" label="设备名称" min-width="120" show-overflow-tooltip />
        <el-table-column prop="title" label="文档" min-width="200" show-overflow-tooltip />
        <el-table-column prop="version" label="版本" width="80" />
        <el-table-column prop="due_date" label="复审日期" width="110" />
        <el-table-column label="状态" width="104">
          <template #default="{ row }">
            <el-tag :type="severityType(row.severity)" size="small">{{ row.label }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="对应对象" width="88">
          <template #default="{ row }">
            <el-button v-if="makeLink(row, 'reviews')" link type="primary" size="small" @click.stop="goTo(makeLink(row, 'reviews'))">
              {{ makeLink(row, 'reviews').label }} →
            </el-button>
            <span v-else>—</span>
          </template>
        </el-table-column>
      </el-table>
    </el-card>

    <!-- 待办事项 -->
    <el-row :gutter="16">
      <el-col :xs="24" :lg="8">
        <el-card style="margin-bottom:16px;">
          <template #header><strong>待审批</strong></template>
          <el-table :data="reminders.approvals" stripe size="small" empty-text="无待审批" style="cursor:pointer;" @row-click="(row) => openDetail(row, 'approvals')">
            <el-table-column prop="doc_name" label="文档" min-width="160" show-overflow-tooltip />
            <el-table-column prop="created_by" label="提交者" width="110" />
            <el-table-column label="对应对象" width="88">
              <template #default="{ row }">
                <el-button link type="primary" size="small" @click.stop="goTo(makeLink(row, 'approvals'))">
                  {{ makeLink(row, 'approvals').label }} →
                </el-button>
              </template>
            </el-table-column>
          </el-table>
          <div style="margin-top:8px;text-align:right;">
            <el-button link type="primary" @click="$router.push('/approvals')">前往审批 →</el-button>
          </div>
        </el-card>
      </el-col>

      <el-col :xs="24" :lg="8">
        <el-card style="margin-bottom:16px;">
          <template #header><strong>借阅中</strong></template>
          <el-table :data="reminders.borrowed" stripe size="small" empty-text="无借阅中文档" style="cursor:pointer;" @row-click="(row) => openDetail(row, 'borrowed')">
            <el-table-column prop="doc_name" label="文档" min-width="112" show-overflow-tooltip />
            <el-table-column prop="borrower" label="借阅人" width="84" show-overflow-tooltip />
            <el-table-column prop="expected_return_date" label="应还日" width="92" />
            <el-table-column label="对应对象" width="88">
              <template #default="{ row }">
                <el-button link type="primary" size="small" @click.stop="goTo(makeLink(row, 'borrowed'))">
                  {{ makeLink(row, 'borrowed').label }} →
                </el-button>
              </template>
            </el-table-column>
          </el-table>
          <div style="margin-top:8px;text-align:right;">
            <el-button link type="primary" @click="$router.push('/borrowing')">查看借阅 →</el-button>
          </div>
        </el-card>
      </el-col>

      <el-col :xs="24" :lg="8">
        <el-card style="margin-bottom:16px;">
          <template #header><strong>备件预警 / 待变更</strong></template>
          <el-tabs v-model="todoTab">
            <el-tab-pane label="备件预警" name="alerts">
              <el-table :data="reminders.spare_alerts" stripe size="small" empty-text="无预警" style="cursor:pointer;" @row-click="(row) => openDetail(row, 'spare_alerts')">
                <el-table-column prop="spare_part_id" label="备件ID" width="90" />
                <el-table-column prop="alert_type" label="预警类型" min-width="120">
                  <template #default="{ row }">{{ spareAlertTypeLabel(row.alert_type) }}</template>
                </el-table-column>
                <el-table-column prop="current_stock" label="当前库存" width="100" />
                <el-table-column label="对应对象" width="88">
                  <template #default="{ row }">
                    <el-button link type="primary" size="small" @click.stop="goTo(makeLink(row, 'spare_alerts'))">
                      {{ makeLink(row, 'spare_alerts').label }} →
                    </el-button>
                  </template>
                </el-table-column>
              </el-table>
            </el-tab-pane>
            <el-tab-pane label="待变更" name="changes">
              <el-table :data="reminders.device_changes" stripe size="small" empty-text="无待变更" style="cursor:pointer;" @row-click="(row) => openDetail(row, 'device_changes')">
                <el-table-column label="设备" min-width="130">
                  <template #default="{ row }">
                    <div style="line-height:1.4;">{{ row.device_name || '—' }}</div>
                    <div style="color:#909399;font-size:12px;line-height:1.4;">
                      {{ row.device_code || ('ID ' + row.device_id) }}
                    </div>
                  </template>
                </el-table-column>
                <el-table-column prop="new_status" label="目标状态" width="96">
                  <template #default="{ row }">{{ deviceStatusLabel(row.new_status) }}</template>
                </el-table-column>
                <el-table-column prop="reason" label="原因" min-width="120" show-overflow-tooltip />
                <el-table-column label="对应对象" width="88">
                  <template #default="{ row }">
                    <el-button link type="primary" size="small" @click.stop="goTo(makeLink(row, 'device_changes'))">
                      {{ makeLink(row, 'device_changes').label }} →
                    </el-button>
                  </template>
                </el-table-column>
              </el-table>
            </el-tab-pane>
          </el-tabs>
        </el-card>
      </el-col>
    </el-row>

    <!-- 点击提醒行查看详情 -->
    <el-dialog v-model="detailVisible" :title="detail.title" width="560px" destroy-on-close>
      <el-descriptions :column="1" border size="small">
        <el-descriptions-item v-for="item in detail.items" :key="item.label" :label="item.label">
          {{ item.value }}
        </el-descriptions-item>
      </el-descriptions>
      <template #footer>
        <el-button @click="detailVisible = false">关闭</el-button>
        <el-button v-if="detail.deviceId" @click="goTo(`/devices/${detail.deviceId}`)">
          查看设备详情
        </el-button>
        <el-button v-if="detail.canCalibrate" type="success" @click="openCalibrationDialog">
          完成校准
        </el-button>
        <el-button v-if="detail.link" type="primary" @click="goTo(detail.link)">
          {{ detail.link.label }}
        </el-button>
      </template>
    </el-dialog>

    <!-- 文档型校准提醒：完成校准 -->
    <el-dialog v-model="calibrationVisible" title="完成校准" width="480px" destroy-on-close>
      <el-alert
        type="info"
        :closable="false"
        title="登记本次校准后，系统按「校准日期 + 周期」自动算出下次到期日，并写入审计日志。"
        show-icon
        style="margin-bottom:16px;"
      />
      <div class="calibration-summary">
        <div>设备：{{ calibrationState.deviceLabel || '—' }}</div>
        <div>文档：{{ calibrationState.docName || '—' }}</div>
        <div>当前到期日：{{ calibrationState.currentDueDate || '—' }}</div>
      </div>
      <el-form :model="calibrationForm" label-width="100px">
        <el-form-item label="校准日期" required>
          <el-date-picker
            v-model="calibrationForm.calibrated_date"
            type="date"
            value-format="YYYY-MM-DD"
            placeholder="请选择本次校准日期"
            :clearable="false"
            :disabled-date="disableFutureDate"
            style="width:100%;"
          />
        </el-form-item>
        <el-form-item label="校准周期" required>
          <el-input-number
            v-model="calibrationForm.cycle_days"
            :min="1"
            :max="3650"
            controls-position="right"
            style="width:140px;"
          />
          <span style="margin-left:8px;color:var(--text-muted);">天</span>
        </el-form-item>
        <el-form-item label="下次到期日">
          <span class="next-due-preview">{{ nextDuePreview || '—' }}</span>
        </el-form-item>
        <el-form-item label="备注">
          <el-input
            v-model="calibrationForm.remark"
            type="textarea"
            :rows="2"
            maxlength="200"
            show-word-limit
            placeholder="选填，例如：校准机构、证书编号、校准结论"
          />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="calibrationVisible = false">取消</el-button>
        <el-button type="primary" :loading="calibrationSaving" @click="submitCalibration">
          确认完成
        </el-button>
      </template>
    </el-dialog>
  </div>
</template>


<script>
import { ref, reactive, computed, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { Refresh } from '@element-plus/icons-vue'
import { ElMessage } from 'element-plus'
import api from '../api/auth'
import { completeDocumentCalibration } from '../api/documents'
import {
  deviceStatusLabel,
  maintenanceTypeLabel as maintTypeLabel,
  spareAlertTypeLabel,
} from '../utils/fieldLabels'

export default {
  name: 'RemindersPage',
  components: { Refresh },
  setup() {
    const loading = ref(false)
    const todoTab = ref('alerts')
    const reminders = reactive({
      calibration: [], maintenance: [], approvals: [],
      borrowed: [], spare_alerts: [], device_changes: [], reviews: [],
    })
    const summary = reactive({})

    const load = async () => {
      loading.value = true
      try {
        const res = await api.get('/api/v1/dashboard/reminders', { params: { days: 60 } })
        const data = res.data
        Object.keys(reminders).forEach((key) => {
          reminders[key] = data[key] || []
        })
        Object.assign(summary, data.summary || {})
      } catch (e) {
        // 错误由 Axios 拦截器统一处理
      } finally {
        loading.value = false
      }
    }

    const severityType = (s) => ({ danger: 'danger', warning: 'warning', info: 'info' }[s] || 'info')

    const router = useRouter()
    const detailVisible = ref(false)
    const detail = reactive({
      title: '', items: [], deviceId: null, link: null,
      canCalibrate: false, calibrateDocId: null,
    })

    const calibrationVisible = ref(false)
    const calibrationSaving = ref(false)
    const calibrationForm = reactive({ calibrated_date: '', cycle_days: 365, remark: '' })
    const calibrationState = reactive({
      docId: null, docName: '', currentDueDate: '', deviceLabel: '',
    })

    const addItem = (items, label, value) => {
      if (value !== null && value !== undefined && value !== '') items.push({ label, value })
    }
    const daysText = (days) => {
      if (days === null || days === undefined) return ''
      if (days < 0) return `已逾期 ${Math.abs(days)} 天`
      if (days === 0) return '今天到期'
      return `剩余 ${days} 天`
    }
    const sourceLabel = (source) => ({
      document: '校准文档',
      maintenance_plan: '维护计划',
      calibration_profile: '校准档案',
    }[source] || '—')

    // 每条提醒对应的实体入口：详情弹窗与列表行共用，保证两处跳转一致
    const makeLink = (row, category) => {
      const deviceId = row.device_id || null
      if (category === 'calibration') {
        if (row.source === 'maintenance_plan') {
          return { label: '校准计划', path: `/maintenance/${deviceId}`, query: { plan: row.id } }
        }
        if (row.source === 'calibration_profile') {
          return { label: '校准档案', path: '/calibration', query: { device: deviceId } }
        }
        return { label: '校准文档', path: '/documents', query: { doc: row.id, q: row.title || '' } }
      }
      if (category === 'maintenance') {
        return { label: '维护计划', path: `/maintenance/${deviceId}`, query: { plan: row.id } }
      }
      if (category === 'reviews') {
        return { label: '文档', path: '/documents', query: { doc: row.id, q: row.title || '' } }
      }
      if (category === 'approvals') return { label: '审批任务', path: '/approvals' }
      if (category === 'borrowed') return { label: '借阅管理', path: '/borrowing' }
      if (category === 'spare_alerts') return { label: '备件管理', path: '/spare-parts' }
      if (category === 'device_changes') return { label: '审批任务', path: '/approvals' }
      return null
    }

    const formatLocalDate = (value) => {
      const pad = (n) => String(n).padStart(2, '0')
      return `${value.getFullYear()}-${pad(value.getMonth() + 1)}-${pad(value.getDate())}`
    }
    const disableFutureDate = (date) => {
      const today = new Date()
      today.setHours(0, 0, 0, 0)
      return date > today
    }

    // 下次到期日预览：校准日期 + 周期（天）
    const nextDuePreview = computed(() => {
      if (!calibrationForm.calibrated_date) return ''
      const cycle = Number(calibrationForm.cycle_days)
      if (!Number.isFinite(cycle) || cycle <= 0) return ''
      const base = new Date(`${calibrationForm.calibrated_date}T00:00:00`)
      if (Number.isNaN(base.getTime())) return ''
      base.setDate(base.getDate() + cycle)
      return formatLocalDate(base)
    })

    const openCalibrationDialog = () => {
      if (!detail.canCalibrate || !detail.calibrateDocId) return
      Object.assign(calibrationState, {
        docId: detail.calibrateDocId,
        docName: detail.items.find((i) => i.label === '来源名称')?.value || '',
        currentDueDate: detail.items.find((i) => i.label === '到期日')?.value || '',
        deviceLabel: detail.items.find((i) => i.label === '设备编码')?.value || '',
      })
      calibrationForm.calibrated_date = formatLocalDate(new Date())
      calibrationForm.cycle_days = 365
      calibrationForm.remark = ''
      detailVisible.value = false
      calibrationVisible.value = true
    }

    const submitCalibration = async () => {
      if (!calibrationForm.calibrated_date) {
        ElMessage.warning('请选择本次校准日期')
        return
      }
      if (!calibrationForm.cycle_days || calibrationForm.cycle_days <= 0) {
        ElMessage.warning('校准周期必须大于 0 天')
        return
      }
      calibrationSaving.value = true
      try {
        const res = await completeDocumentCalibration(calibrationState.docId, {
          calibrated_date: calibrationForm.calibrated_date,
          cycle_days: calibrationForm.cycle_days,
          remark: calibrationForm.remark.trim(),
        })
        const nextDue = res?.calibration_due_date ? `，下次到期日 ${res.calibration_due_date}` : ''
        ElMessage.success(`已完成校准${nextDue}`)
        calibrationVisible.value = false
        await load()
      } catch (e) {
        const raw = e?.response?.data?.detail
        const msg = typeof raw === 'object' ? raw?.message || raw?.detail : raw
        ElMessage.error(msg || '提交失败，请重试')
      } finally {
        calibrationSaving.value = false
      }
    }

    const openDetail = (row, category) => {
      const items = []
      let title = '提醒详情'
      let link = null
      let canCalibrate = false
      let calibrateDocId = null
      const deviceId = row.device_id || null

      if (category === 'calibration') {
        title = '校准到期提醒详情'
        addItem(items, '设备编码', row.device_code)
        addItem(items, '设备名称', row.device_name)
        addItem(items, '来源', sourceLabel(row.source))
        addItem(items, '来源名称', row.title)
        addItem(items, '到期日', row.due_date)
        addItem(items, '剩余时间', daysText(row.days_left))
        addItem(items, '状态', row.label)
        link = makeLink(row, 'calibration')
        if (row.source === 'document') {
          canCalibrate = true
          calibrateDocId = row.id
        }
      } else if (category === 'maintenance') {
        title = '维护到期提醒详情'
        addItem(items, '设备编码', row.device_code)
        addItem(items, '设备名称', row.device_name)
        addItem(items, '维护类型', maintTypeLabel(row.maintenance_type))
        addItem(items, '到期日', row.due_date)
        addItem(items, '剩余时间', daysText(row.days_left))
        addItem(items, '状态', row.label)
        link = makeLink(row, 'maintenance')
      } else if (category === 'reviews') {
        title = '文档待复审详情'
        addItem(items, '设备编码', row.device_code)
        addItem(items, '设备名称', row.device_name)
        addItem(items, '文档', row.title)
        addItem(items, '版本', row.version)
        addItem(items, '复审日期', row.due_date)
        addItem(items, '剩余时间', daysText(row.days_left))
        addItem(items, '状态', row.label)
        link = makeLink(row, 'reviews')
      } else if (category === 'approvals') {
        title = '待审批详情'
        addItem(items, '审批ID', row.id)
        addItem(items, '文档', row.doc_name)
        addItem(items, '提交者', row.created_by)
        addItem(items, '提交时间', row.created_at)
        link = makeLink(row, 'approvals')
      } else if (category === 'borrowed') {
        title = '借阅中详情'
        addItem(items, '借阅ID', row.id)
        addItem(items, '文档', row.doc_name)
        addItem(items, '借阅人', row.borrower)
        addItem(items, '应还日', row.expected_return_date)
        addItem(items, '状态', row.severity === 'danger' ? '已逾期' : '借阅中')
        link = makeLink(row, 'borrowed')
      } else if (category === 'spare_alerts') {
        title = '备件预警详情'
        addItem(items, '预警ID', row.id)
        addItem(items, '备件ID', row.spare_part_id)
        addItem(items, '预警类型', spareAlertTypeLabel(row.alert_type))
        addItem(items, '当前库存', row.current_stock)
        addItem(items, '预警阈值', row.threshold)
        link = makeLink(row, 'spare_alerts')
      } else if (category === 'device_changes') {
        title = '待变更详情'
        addItem(items, '申请ID', row.id)
        addItem(items, '设备编码', row.device_code)
        addItem(items, '设备名称', row.device_name)
        addItem(items, '目标状态', deviceStatusLabel(row.new_status))
        addItem(items, '变更原因', row.reason)
        link = makeLink(row, 'device_changes')
      }

      Object.assign(detail, { title, items, deviceId, link, canCalibrate, calibrateDocId })
      detailVisible.value = true
    }

    const goTo = (link) => {
      detailVisible.value = false
      if (!link) return
      if (typeof link === 'string') {
        router.push(link)
        return
      }
      router.push({ path: link.path, query: link.query || {} })
    }

    onMounted(load)
    return {
      loading, todoTab, reminders, summary, load, severityType, maintTypeLabel,
      deviceStatusLabel, spareAlertTypeLabel,
      detailVisible, detail, openDetail, goTo, makeLink,
      calibrationVisible, calibrationSaving, calibrationForm, calibrationState,
      disableFutureDate, openCalibrationDialog, submitCalibration, nextDuePreview,
    }
  },
}
</script>

<style scoped>
/* 概览面板：七项等宽排列，用 1px 间隙形成分隔线，避免最后一项折行 */
.summary-panel {
  display: grid;
  grid-template-columns: repeat(7, minmax(0, 1fr));
  gap: 1px;
  background: var(--border-subtle);
  border: 1px solid var(--border-subtle);
  border-radius: var(--radius-lg);
  box-shadow: var(--shadow-sm);
  margin-bottom: 16px;
  overflow: hidden;
}

.summary-item {
  display: flex;
  flex-direction: column;
  justify-content: center;
  gap: 4px;
  min-width: 0;
  padding: 16px 14px;
  background: var(--surface-card);
}

.summary-item__value {
  font-size: 24px;
  font-weight: 700;
  line-height: 1.1;
  letter-spacing: -0.8px;
  color: var(--text-strong);
  font-variant-numeric: tabular-nums;
}

.summary-item__label {
  font-size: 12.5px;
  color: var(--text-muted);
  line-height: 1.4;
  white-space: nowrap;
}

.calibration-summary {
  display: flex;
  flex-direction: column;
  gap: 6px;
  padding: 12px 14px;
  margin-bottom: 16px;
  border: 1px solid var(--border-subtle);
  border-radius: var(--radius-md);
  background: var(--surface-sunken);
  font-size: 13px;
  color: var(--text-muted);
}

.next-due-preview {
  font-size: 14px;
  font-weight: 600;
  color: var(--el-color-primary);
}

@media (max-width: 1280px) {
  .summary-panel { grid-template-columns: repeat(4, minmax(0, 1fr)); }
}

@media (max-width: 768px) {
  .summary-panel { margin-bottom: 12px; grid-template-columns: repeat(2, minmax(0, 1fr)); }
  .summary-item { padding: 12px 14px; }
  .summary-item__value { font-size: 20px; }
  .summary-item__label { font-size: 11.5px; }
}

/* 设备编码（如 DEMO-HPLC-001）与维护类型保持单行，不因列宽压缩而折行 */
:deep(.col-code .cell) {
  white-space: nowrap;
  font-size: 12px;
}
:deep(.col-type .cell) {
  white-space: nowrap;
}
</style>
