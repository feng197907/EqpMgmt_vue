<template>
  <div>
    <div class="page-header">
      <div>
        <h2 style="margin:0;">提醒中心</h2>
        <p style="margin:4px 0 0;color:#909399;">
          校准到期、维护到期与待办事项集中展示（共 {{ summary.total || 0 }} 项）
        </p>
      </div>
      <el-button @click="load" :loading="loading">
        <el-icon><Refresh /></el-icon> 刷新
      </el-button>
    </div>

    <!-- 概览卡片 -->
    <el-row :gutter="12" style="margin-bottom:16px;">
      <el-col :xs="12" :sm="8" :md="4">
        <el-card shadow="never" class="summary-card">
          <div class="summary-value">{{ summary.calibration_count || 0 }}</div>
          <div class="summary-label">校准到期</div>
        </el-card>
      </el-col>
      <el-col :xs="12" :sm="8" :md="4">
        <el-card shadow="never" class="summary-card">
          <div class="summary-value">{{ summary.maintenance_count || 0 }}</div>
          <div class="summary-label">维护到期</div>
        </el-card>
      </el-col>
      <el-col :xs="12" :sm="8" :md="4">
        <el-card shadow="never" class="summary-card">
          <div class="summary-value">{{ summary.approvals_count || 0 }}</div>
          <div class="summary-label">待审批</div>
        </el-card>
      </el-col>
      <el-col :xs="12" :sm="8" :md="4">
        <el-card shadow="never" class="summary-card">
          <div class="summary-value">{{ summary.borrowed_count || 0 }}</div>
          <div class="summary-label">借阅中</div>
        </el-card>
      </el-col>
      <el-col :xs="12" :sm="8" :md="4">
        <el-card shadow="never" class="summary-card">
          <div class="summary-value">{{ summary.spare_alerts_count || 0 }}</div>
          <div class="summary-label">备件预警</div>
        </el-card>
      </el-col>
      <el-col :xs="12" :sm="8" :md="4">
        <el-card shadow="never" class="summary-card">
          <div class="summary-value">{{ summary.device_changes_count || 0 }}</div>
          <div class="summary-label">待变更</div>
        </el-card>
      </el-col>
    </el-row>

    <!-- 校准 / 维护到期 -->
    <el-row :gutter="16">
      <el-col :xs="24" :lg="12">
        <el-card style="margin-bottom:16px;">
          <template #header><strong>校准到期提醒</strong></template>
          <el-table :data="reminders.calibration" stripe size="small" empty-text="暂无校准到期提醒">
            <el-table-column prop="device_code" label="设备编码" width="120" />
            <el-table-column prop="device_name" label="设备名称" min-width="140" />
            <el-table-column prop="title" label="来源" width="130" />
            <el-table-column prop="due_date" label="到期日" width="110" />
            <el-table-column label="状态" width="100">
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
            <el-table-column prop="device_code" label="设备编码" width="120" />
            <el-table-column prop="device_name" label="设备名称" min-width="130" />
            <el-table-column prop="maintenance_type" label="类型" width="110" />
            <el-table-column prop="due_date" label="到期日" width="110" />
            <el-table-column label="状态" width="100">
              <template #default="{ row }">
                <el-tag :type="severityType(row.severity)" size="small">{{ row.label }}</el-tag>
              </template>
            </el-table-column>
          </el-table>
        </el-card>
      </el-col>
    </el-row>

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
            <el-table-column prop="doc_name" label="文档" min-width="140" show-overflow-tooltip />
            <el-table-column prop="borrower" label="借阅人" width="100" />
            <el-table-column prop="expected_return_date" label="应还日" width="110" />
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
                <el-table-column prop="alert_type" label="预警类型" min-width="120" />
                <el-table-column prop="current_stock" label="当前库存" width="100" />
              </el-table>
            </el-tab-pane>
            <el-tab-pane label="待变更" name="changes">
              <el-table :data="reminders.device_changes" stripe size="small" empty-text="无待变更">
                <el-table-column prop="device_id" label="设备ID" width="90" />
                <el-table-column prop="new_status" label="目标状态" width="110" />
                <el-table-column prop="reason" label="原因" min-width="140" show-overflow-tooltip />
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

export default {
  name: 'RemindersPage',
  components: { Refresh },
  setup() {
    const loading = ref(false)
    const todoTab = ref('alerts')
    const reminders = reactive({
      calibration: [], maintenance: [], approvals: [],
      borrowed: [], spare_alerts: [], device_changes: [],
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
    return { loading, todoTab, reminders, summary, load, severityType }
  },
}
</script>

<style scoped>
.page-header { display:flex; justify-content:space-between; align-items:center; margin-bottom:16px; }
.summary-card { text-align:center; }
.summary-value { font-size:24px; font-weight:600; color:#303133; }
.summary-label { font-size:12px; color:#909399; margin-top:4px; }
</style>
