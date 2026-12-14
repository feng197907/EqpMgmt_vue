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
          <el-table :data="reminders.calibration" stripe size="small" empty-text="暂无校准到期提醒">
            <el-table-column prop="device_code" label="设备编码" width="118" class-name="col-code" />
            <el-table-column prop="device_name" label="设备名称" min-width="80" show-overflow-tooltip />
            <el-table-column prop="title" label="来源" width="78" show-overflow-tooltip />
            <el-table-column prop="due_date" label="到期日" width="104" />
            <el-table-column label="状态" width="104">
              <template #default="{ row }">
                <el-tag :type="severityType(row.severity)" size="small">{{ row.label }}</el-tag>
              </template>
            </el-table-column>
          </el-table>
        </el-card>
      </el-col>

      <el-col :xs="24" :lg="12">
        <el-card style="margin-bottom:16px;">
          <template #header><strong>维护到期提醒（7 日内）</strong></template>
          <el-table :data="reminders.maintenance" stripe size="small" empty-text="暂无维护到期提醒">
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
          </el-table>
        </el-card>
      </el-col>
    </el-row>

    <!-- 文档定期复审 -->
    <el-card style="margin-bottom:16px;">
      <template #header><strong>文档待复审（30 日内）</strong></template>
      <el-table :data="reminders.reviews" stripe size="small" empty-text="暂无待复审文档">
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
      </el-table>
    </el-card>

    <!-- 待办事项 -->
    <el-row :gutter="16">
      <el-col :xs="24" :lg="8">
        <el-card style="margin-bottom:16px;">
          <template #header><strong>待审批</strong></template>
          <el-table :data="reminders.approvals" stripe size="small" empty-text="无待审批">
            <el-table-column prop="doc_name" label="文档" min-width="160" show-overflow-tooltip />
            <el-table-column prop="created_by" label="提交者" width="110" />
          </el-table>
          <div style="margin-top:8px;text-align:right;">
            <el-button link type="primary" @click="$router.push('/approvals')">前往审批 →</el-button>
          </div>
        </el-card>
      </el-col>

      <el-col :xs="24" :lg="8">
        <el-card style="margin-bottom:16px;">
          <template #header><strong>借阅中</strong></template>
          <el-table :data="reminders.borrowed" stripe size="small" empty-text="无借阅中文档">
            <el-table-column prop="doc_name" label="文档" min-width="112" show-overflow-tooltip />
            <el-table-column prop="borrower" label="借阅人" width="84" show-overflow-tooltip />
            <el-table-column prop="expected_return_date" label="应还日" width="92" />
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
              <el-table :data="reminders.spare_alerts" stripe size="small" empty-text="无预警">
                <el-table-column prop="spare_part_id" label="备件ID" width="90" />
                <el-table-column prop="alert_type" label="预警类型" min-width="120">
                  <template #default="{ row }">{{ spareAlertTypeLabel(row.alert_type) }}</template>
                </el-table-column>
                <el-table-column prop="current_stock" label="当前库存" width="100" />
              </el-table>
            </el-tab-pane>
            <el-tab-pane label="待变更" name="changes">
              <el-table :data="reminders.device_changes" stripe size="small" empty-text="无待变更">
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
              </el-table>
            </el-tab-pane>
          </el-tabs>
        </el-card>
      </el-col>
    </el-row>
  </div>
</template>


<script>
import { ref, reactive, onMounted } from 'vue'
import { Refresh } from '@element-plus/icons-vue'
import api from '../api/auth'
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

    onMounted(load)
    return {
      loading, todoTab, reminders, summary, load, severityType, maintTypeLabel,
      deviceStatusLabel, spareAlertTypeLabel,
    }
  },
}
</script>

<style scoped>
/* 概览面板：六项合成一块，用细线分隔，比六个独立白块规整 */
.summary-panel {
  display: grid;
  grid-template-columns: repeat(6, minmax(0, 1fr));
  background: var(--surface-card);
  border: 1px solid var(--border-subtle);
  border-radius: var(--radius-lg);
  box-shadow: var(--shadow-sm);
  margin-bottom: 16px;
  overflow: hidden;
}

.summary-item {
  display: flex;
  flex-direction: column;
  gap: 4px;
  padding: 16px 18px;
  border-right: 1px solid #F4F5F7;
}

.summary-item:last-child { border-right: none; }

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
}

@media (max-width: 1200px) {
  .summary-panel { grid-template-columns: repeat(3, minmax(0, 1fr)); }
  .summary-item:nth-child(3n) { border-right: none; }
  .summary-item:nth-child(-n+3) { border-bottom: 1px solid #F4F5F7; }
}

@media (max-width: 768px) {
  .summary-panel { margin-bottom: 12px; }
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
