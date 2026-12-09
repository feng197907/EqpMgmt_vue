<template>
  <div>
    <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:16px;">
      <h2 style="margin:0;">审计日志</h2>
      <el-button type="primary" plain @click="exportLogs">
        <el-icon style="margin-right:4px;"><Download /></el-icon>导出 Excel
      </el-button>
    </div>

    <!-- Filter -->
    <el-card style="margin-bottom:16px;">
      <el-form :inline="true">
        <el-form-item label="操作人">
          <el-input v-model="filters.user" placeholder="用户名（模糊）" clearable style="width:160px;" />
        </el-form-item>
        <el-form-item label="操作">
          <el-input v-model="filters.action" placeholder="操作类型" clearable style="width:160px;" />
        </el-form-item>
        <el-form-item label="目标类型">
          <el-select v-model="filters.target_type" placeholder="全部" clearable style="width:160px;">
            <el-option v-for="t in targetTypes" :key="t" :label="t" :value="t" />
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
        <el-table-column prop="id" label="ID" width="70" />
        <el-table-column prop="log_time" label="时间" width="170" />
        <el-table-column prop="user" label="用户" width="120" />
        <el-table-column prop="action" label="操作" width="160" />
        <el-table-column prop="target_type" label="目标类型" width="120" />
        <el-table-column prop="target_id" label="目标ID" width="80" />
        <el-table-column prop="details" label="详情" min-width="180" show-overflow-tooltip />
        <el-table-column prop="before_value" label="操作前值" width="140" show-overflow-tooltip />
        <el-table-column prop="after_value" label="操作后值" width="140" show-overflow-tooltip />
        <el-table-column prop="reason" label="修改原因" width="140" show-overflow-tooltip />
        <el-table-column prop="ip_address" label="IP" width="140" />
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
    }
  },
}
</script>
