<template>
  <div>
    <div class="page-header">
      <div class="page-header-left">
        <h1 class="page-title">审计日志</h1>
        <p class="page-subtitle">关键操作全程留痕，可按条件筛选并导出备查</p>
      </div>
      <div class="page-header-right">
        <el-button type="primary" plain @click="exportLogs">
          <el-icon style="margin-right:4px;"><Download /></el-icon>导出 Excel
        </el-button>
      </div>
    </div>

    <!-- Filter -->
    <el-card class="form-card">
      <el-form :inline="true">
        <el-form-item label="操作人">
          <el-input v-model="filters.user" placeholder="用户名（模糊）" clearable style="width:160px;" />
        </el-form-item>
        <el-form-item label="操作">
          <el-select v-model="filters.action" placeholder="全部" clearable filterable style="width:170px;">
            <el-option v-for="a in actionOptions" :key="a.value" :label="a.label" :value="a.value" />
          </el-select>
        </el-form-item>
        <el-form-item label="目标类型">
          <el-select v-model="filters.target_type" placeholder="全部" clearable style="width:150px;">
            <el-option v-for="t in targetTypes" :key="t" :label="targetLabel(t)" :value="t" />
          </el-select>
        </el-form-item>
        <el-form-item label="时间范围">
          <el-date-picker
            v-model="dateRange"
            type="daterange"
            value-format="YYYY-MM-DD"
            range-separator="至"
            start-placeholder="开始日期"
            end-placeholder="结束日期"
            style="width:260px;"
          />
        </el-form-item>
        <el-form-item>
          <el-button type="primary" @click="applyFilters">查询</el-button>
          <el-button @click="resetFilters">重置</el-button>
        </el-form-item>
      </el-form>
    </el-card>

    <el-card>
      <el-table :data="logs" stripe v-loading="loading" empty-text="暂无审计日志">
        <el-table-column prop="id" label="ID" width="64" />
        <el-table-column label="时间" width="158">
          <template #default="{ row }">{{ formatTime(row.log_time) }}</template>
        </el-table-column>
        <el-table-column prop="user" label="操作人" width="124" class-name="col-user" />
        <el-table-column label="操作" width="148">
          <template #default="{ row }">
            <el-tag :type="actionType(row.action)" size="small">{{ actionLabel(row.action) }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="目标类型" width="108">
          <template #default="{ row }">{{ targetLabel(row.target_type) }}</template>
        </el-table-column>
        <el-table-column prop="target_id" label="目标 ID" width="80" />
        <el-table-column prop="details" label="详情" min-width="200" show-overflow-tooltip />
        <el-table-column prop="before_value" label="操作前值" width="130" show-overflow-tooltip />
        <el-table-column prop="after_value" label="操作后值" width="130" show-overflow-tooltip />
        <el-table-column prop="reason" label="修改原因" width="130" show-overflow-tooltip />
        <el-table-column prop="ip_address" label="IP" width="130" />
      </el-table>
      <div style="margin-top:16px;text-align:right;">
        <el-pagination
          v-model:current-page="page"
          :page-size="50"
          layout="prev, pager, next"
          :total="total"
          @current-change="load"
        />
      </div>
    </el-card>
  </div>
</template>

<style scoped>
:deep(.col-user .cell) {
  white-space: nowrap;
}
</style>

<script>
import { ref, reactive, onMounted } from 'vue'
import { Download } from '@element-plus/icons-vue'
import { ElMessage } from 'element-plus'
import api from '../api/auth'

export default {
  name: 'AuditLogsPage',
  components: { Download },
  setup() {
    const logs = ref([])
    const loading = ref(false)
    const page = ref(1)
    const total = ref(0)
    const targetTypes = ref([])
    const dateRange = ref([])
    const filters = reactive({ user: '', action: '', target_type: '' })

    const activeFilters = () => ({
      user: filters.user,
      action: filters.action,
      target_type: filters.target_type,
      start_date: dateRange.value?.[0] || '',
      end_date: dateRange.value?.[1] || '',
    })

    const buildParams = () => {
      const params = { page: page.value, page_size: 50 }
      const applied = activeFilters()
      if (applied.user) params.user = applied.user
      if (applied.action) params.action = applied.action
      if (applied.target_type) params.target_type = applied.target_type
      if (applied.start_date) params.start_date = applied.start_date
      if (applied.end_date) params.end_date = applied.end_date
      return params
    }

    const load = async () => {
      loading.value = true
      try {
        const res = await api.get('/api/v1/audit-logs', { params: buildParams() })
        const data = Array.isArray(res.data) ? res.data : []
        logs.value = Array.isArray(data) ? data : (data.items || [])
        total.value = logs.value.length >= 50
          ? page.value * 50 + 1
          : (page.value - 1) * 50 + logs.value.length
      } catch (e) {
        ElMessage.error('加载审计日志失败')
      } finally {
        loading.value = false
      }
    }

    const loadTargetTypes = async () => {
      try {
        const res = await api.get('/api/v1/audit-logs/target-types')
        targetTypes.value = res.data || []
      } catch (e) { /* ignore */ }
    }

    // 审计动作与目标类型的中文映射：把后端枚举直接丢给使用者没有意义
    const ACTION_LABELS = {
      approve_device_change: '通过设备变更',
      approve_request: '通过审批',
      archive_doc_version: '归档文档版本',
      borrow_document: '借阅文档',
      cancel_password_reset: '撤销密码重置',
      change_password: '修改密码',
      close_maintenance_plan: '关闭维护计划',
      consume_spare_part: '消耗备件',
      create_device: '新增设备',
      create_device_change: '提交设备变更',
      create_maintenance_plan: '新增维护计划',
      create_maintenance_record: '新增维护记录',
      create_password_reset: '申请密码重置',
      create_repair_record: '新增维修记录',
      create_signature: '创建签名',
      create_spare_part: '新增备件',
      create_user: '新增用户',
      delete_borrow_record: '删除借阅记录',
      delete_device: '删除设备',
      delete_document: '删除文档',
      delete_maintenance_plan: '删除维护计划',
      delete_repair_record: '删除维修记录',
      delete_signature: '删除签名',
      delete_spare_part: '删除备件',
      delete_user: '删除用户',
      download_doc_version: '下载历史版本',
      download_document: '下载文档',
      export_audit_log: '导出审计日志',
      inbound_spare_part: '备件入库',
      process_password_reset: '处理密码重置',
      reject_device_change: '驳回设备变更',
      reject_request: '驳回审批',
      resolve_alert: '处理库存预警',
      return_document: '归还文档',
      submit_document: '提交文档',
      unlock_esign: '解锁签名',
      update_device: '更新设备',
      update_maintenance_plan: '更新维护计划',
      update_setting: '更新系统设置',
      update_spare_part: '更新备件',
      update_user: '更新用户',
      upload_document: '上传文档',
    }

    const TARGET_LABELS = {
      approval: '审批单',
      audit_log: '审计日志',
      borrow_record: '借阅记录',
      device: '设备',
      device_change: '设备变更',
      document: '文档',
      electronic_signature: '电子签名',
      esign_lockout: '签名锁定',
      maintenance_plan: '维护计划',
      maintenance_record: '维护记录',
      password_reset: '密码重置',
      repair_record: '维修记录',
      spare_part: '备件',
      spare_part_alert: '库存预警',
      system_setting: '系统设置',
      user: '用户',
    }

    const actionLabel = (a) => ACTION_LABELS[a] || a || '—'
    const targetLabel = (t) => TARGET_LABELS[t] || t || '—'

    // 按语义给动作着色：新增绿 / 删除红 / 驳回橙 / 变更蓝
    const actionType = (a) => {
      if (!a) return 'info'
      if (/^(create|upload|submit|inbound|borrow|approve|process|resolve)/.test(a)) return 'success'
      if (/^delete/.test(a)) return 'danger'
      if (/^reject/.test(a)) return 'warning'
      if (/^(update|change|close|unlock|archive|return|download|export)/.test(a)) return 'primary'
      return 'info'
    }

    const formatTime = (v) => {
      if (!v) return '—'
      const str = String(v).replace('T', ' ')
      return str.length > 19 ? str.slice(0, 19) : str
    }

    const actionOptions = Object.keys(ACTION_LABELS).map((k) => ({ value: k, label: ACTION_LABELS[k] }))

    const applyFilters = () => { page.value = 1; load() }

    const resetFilters = () => {
      filters.user = ''
      filters.action = ''
      filters.target_type = ''
      dateRange.value = []
      page.value = 1
      load()
    }

    const exportLogs = async () => {
      try {
        const params = buildParams()
        delete params.page
        delete params.page_size
        const res = await api.get('/api/v1/audit-logs/export', { params, responseType: 'blob' })
        const blob = new Blob([res.data], {
          type: res.headers['content-type'] || 'application/octet-stream',
        })
        const url = URL.createObjectURL(blob)
        const disposition = res.headers['content-disposition'] || ''
        const match = disposition.match(/filename="?([^";]+)"?/)
        const filename = match ? match[1] : 'audit_log.xlsx'
        const a = document.createElement('a')
        a.href = url
        a.download = filename
        document.body.appendChild(a)
        a.click()
        document.body.removeChild(a)
        URL.revokeObjectURL(url)
        ElMessage.success('审计日志已导出（本次导出已记入审计追踪）')
      } catch (e) {
        ElMessage.error('导出失败')
      }
    }

    onMounted(() => { load(); loadTargetTypes() })
    return {
      logs, loading, page, total, targetTypes, dateRange, filters,
      load, applyFilters, resetFilters, exportLogs,
      actionLabel, targetLabel, actionType, formatTime, actionOptions,
    }
  },
}
</script>
