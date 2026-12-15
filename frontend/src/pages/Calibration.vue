<template>
  <div class="calibration-page">
    <div class="page-header">
      <div class="page-header-left">
        <h1 class="page-title">计量校准</h1>
        <p class="page-subtitle">校准档案、结果判定与到期提醒</p>
      </div>
      <div class="page-header-right">
        <el-button @click="load" :loading="loading">
          <el-icon><Refresh /></el-icon>
        </el-button>
        <el-button :loading="exporting" @click="doExport">导出 Excel</el-button>
        <el-button @click="openWithoutProfile">
          <el-icon style="margin-right:4px;"><Plus /></el-icon>未建档设备
        </el-button>
      </div>
    </div>

    <!-- 统计 -->
    <div class="stat-grid">
      <div class="stat-card">
        <span class="stat-value">{{ rows.length }}</span>
        <span class="stat-label">已建档设备</span>
      </div>
      <div class="stat-card">
        <span class="stat-value warning">{{ dueSoonCount }}</span>
        <span class="stat-label">30 天内到期</span>
      </div>
      <div class="stat-card">
        <span class="stat-value danger">{{ overdueCount }}</span>
        <span class="stat-label">已逾期</span>
      </div>
      <div class="stat-card">
        <span class="stat-value">{{ withoutProfile.length }}</span>
        <span class="stat-label">未建档设备</span>
      </div>
    </div>

    <!-- 筛选 -->
    <div class="filter-bar">
      <div class="filter-bar-left">
        <el-input
          v-model="keyword"
          class="filter-search"
          placeholder="搜索设备编码或名称"
          clearable
          :prefix-icon="Search"
          @keyup.enter="load"
          @clear="load"
        />
        <el-checkbox v-model="onlyDue" @change="load">只看 30 天内到期</el-checkbox>
        <el-checkbox v-model="overdueOnly" @change="toggleOverdue">只看逾期</el-checkbox>
      </div>
    </div>

    <el-card class="table-card" :body-style="{ padding: 0 }">
      <el-table :data="displayRows" v-loading="loading" stripe empty-text="暂无校准档案，可从未建档设备开始建立">
        <el-table-column prop="device_code" label="设备编码" width="150" />
        <el-table-column prop="device_name" label="设备名称" min-width="160" show-overflow-tooltip />
        <el-table-column label="量程" width="150">
          <template #default="{ row }">
            <span v-if="row.range_min || row.range_max">
              {{ row.range_min || '—' }} ~ {{ row.range_max || '—' }} {{ row.unit || '' }}
            </span>
            <span v-else class="row-meta">—</span>
          </template>
        </el-table-column>
        <el-table-column prop="tolerance" label="允差" width="110">
          <template #default="{ row }">{{ row.tolerance || '—' }}</template>
        </el-table-column>
        <el-table-column label="周期" width="88" align="center">
          <template #default="{ row }">
            <span v-if="row.cycle_days">{{ row.cycle_days }} 天</span>
            <span v-else class="row-meta">—</span>
          </template>
        </el-table-column>
        <el-table-column prop="last_calibrated_at" label="上次校准" width="112">
          <template #default="{ row }">{{ row.last_calibrated_at || '—' }}</template>
        </el-table-column>
        <el-table-column label="下次到期" width="172">
          <template #default="{ row }">
            <div v-if="row.next_due_date" class="due-cell">
              <span>{{ row.next_due_date }}</span>
              <el-tag :type="dueState(row.next_due_date).type" size="small">
                {{ dueState(row.next_due_date).label }}
              </el-tag>
            </div>
            <span v-else class="row-meta">未设置</span>
          </template>
        </el-table-column>
        <el-table-column label="结果" width="90" align="center">
          <template #default="{ row }">
            <el-tag v-if="row.result" :type="resultType(row.result)" size="small">{{ calibrationResultLabel(row.result) }}</el-tag>
            <span v-else class="row-meta">—</span>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="190" fixed="right" align="center">
          <template #default="{ row }">
            <el-button size="small" @click="openProfile(row)" style="padding:4px 8px;">档案</el-button>
            <el-button size="small" type="primary" plain @click="openRecords(row)" style="padding:4px 8px;">
              校准记录
            </el-button>
          </template>
        </el-table-column>
      </el-table>
    </el-card>

    <!-- 校准档案 -->
    <el-dialog
      v-model="profileVisible"
      :title="`校准档案 - ${profileDevice?.device_code || ''}`"
      width="680px"
      :close-on-click-modal="false"
    >
      <el-form label-position="top">
        <el-row :gutter="16">
          <el-col :span="8">
            <el-form-item label="量程下限">
              <el-input v-model="profileForm.range_min" placeholder="如 0" />
            </el-form-item>
          </el-col>
          <el-col :span="8">
            <el-form-item label="量程上限">
              <el-input v-model="profileForm.range_max" placeholder="如 100" />
            </el-form-item>
          </el-col>
          <el-col :span="8">
            <el-form-item label="单位">
              <el-input v-model="profileForm.unit" placeholder="如 ℃ / kg / pH" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="允许误差（允差）">
              <el-input v-model="profileForm.tolerance" placeholder="如 ±0.5℃" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="测量不确定度">
              <el-input v-model="profileForm.uncertainty" placeholder="如 U=0.2℃ (k=2)" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="标准器编号">
              <el-input v-model="profileForm.standard_asset_no" placeholder="标准器 / 标准件编号" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="标准器有效期">
              <el-date-picker
                v-model="profileForm.standard_valid_until"
                type="date"
                value-format="YYYY-MM-DD"
                placeholder="选择日期"
                style="width:100%;"
              />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="校准周期（天）">
              <el-input-number v-model="profileForm.cycle_days" :min="0" :step="30" style="width:100%;" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="上次校准日期">
              <el-date-picker
                v-model="profileForm.last_calibrated_at"
                type="date"
                value-format="YYYY-MM-DD"
                placeholder="选择日期"
                style="width:100%;"
              />
            </el-form-item>
          </el-col>
          <el-col :span="24">
            <el-form-item label="备注">
              <el-input v-model="profileForm.remark" type="textarea" :rows="2" />
            </el-form-item>
          </el-col>
        </el-row>
        <div class="form-hint">下次到期日 = 上次校准日期 + 校准周期，由系统自动计算。</div>
      </el-form>
      <template #footer>
        <el-button @click="profileVisible = false">取消</el-button>
        <el-button type="primary" :loading="profileSaving" @click="saveProfile">保存档案</el-button>
      </template>
    </el-dialog>

    <!-- 校准记录 -->
    <el-dialog
      v-model="recordsVisible"
      :title="`校准记录 - ${recordDevice?.device_code || ''}`"
      width="860px"
      :close-on-click-modal="false"
    >
      <div class="records-head">
        <span class="records-title">历史记录</span>
        <el-button size="small" type="primary" @click="showRecordForm = !showRecordForm">
          {{ showRecordForm ? '收起录入' : '新增校准记录' }}
        </el-button>
      </div>

      <el-form v-if="showRecordForm" label-position="top" class="record-form">
        <el-row :gutter="12">
          <el-col :span="8">
            <el-form-item label="校准日期" required>
              <el-date-picker
                v-model="recordForm.calibrated_at"
                type="date"
                value-format="YYYY-MM-DD"
                placeholder="选择日期"
                style="width:100%;"
              />
            </el-form-item>
          </el-col>
          <el-col :span="8">
            <el-form-item label="校准方式">
              <el-select v-model="recordForm.calibration_type" clearable placeholder="内校 / 外校" style="width:100%;">
                <el-option label="内校" value="内校" />
                <el-option label="外校" value="外校" />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="8">
            <el-form-item label="结果" required>
              <el-select v-model="recordForm.result" style="width:100%;">
                <el-option label="合格" value="合格" />
                <el-option label="限用" value="限用" />
                <el-option label="不合格" value="不合格" />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="8">
            <el-form-item label="证书编号">
              <el-input v-model="recordForm.certificate_no" placeholder="校准证书编号" />
            </el-form-item>
          </el-col>
          <el-col :span="8">
            <el-form-item label="有效期至">
              <el-date-picker
                v-model="recordForm.valid_until"
                type="date"
                value-format="YYYY-MM-DD"
                placeholder="不填则按周期计算"
                style="width:100%;"
              />
            </el-form-item>
          </el-col>
          <el-col :span="8">
            <el-form-item label="执行人 / 机构" required>
              <el-input v-model="recordForm.calibrated_by" placeholder="姓名或校准机构" />
            </el-form-item>
          </el-col>
          <el-col :span="8">
            <el-form-item label="最大偏差">
              <el-input v-model="recordForm.error_deviation" placeholder="如 +0.12℃" />
            </el-form-item>
          </el-col>
          <el-col :span="8">
            <el-form-item label="标准器编号">
              <el-input v-model="recordForm.standard_asset_no" />
            </el-form-item>
          </el-col>
          <el-col :span="8">
            <el-form-item label="标准器有效期">
              <el-date-picker
                v-model="recordForm.standard_valid_until"
                type="date"
                value-format="YYYY-MM-DD"
                style="width:100%;"
              />
            </el-form-item>
          </el-col>
          <el-col :span="24">
            <el-form-item label="备注">
              <el-input v-model="recordForm.remark" type="textarea" :rows="2" />
            </el-form-item>
          </el-col>
        </el-row>
        <div class="record-form-actions">
          <el-button type="primary" :loading="recordSaving" @click="submitRecord">保存记录</el-button>
        </div>
      </el-form>

      <el-table :data="records" size="small" stripe v-loading="recordsLoading" empty-text="暂无校准记录">
        <el-table-column prop="calibrated_at" label="校准日期" width="110" />
        <el-table-column prop="calibration_type" label="方式" width="80">
          <template #default="{ row }">{{ row.calibration_type || '—' }}</template>
        </el-table-column>
        <el-table-column label="结果" width="90">
          <template #default="{ row }">
            <el-tag :type="resultType(row.result)" size="small">{{ calibrationResultLabel(row.result) }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="certificate_no" label="证书编号" min-width="130" show-overflow-tooltip>
          <template #default="{ row }">{{ row.certificate_no || '—' }}</template>
        </el-table-column>
        <el-table-column prop="valid_until" label="有效期至" width="110">
          <template #default="{ row }">{{ row.valid_until || '—' }}</template>
        </el-table-column>
        <el-table-column prop="calibrated_by" label="执行人" width="110" />
        <el-table-column prop="error_deviation" label="最大偏差" width="100">
          <template #default="{ row }">{{ row.error_deviation || '—' }}</template>
        </el-table-column>
      </el-table>
    </el-dialog>

    <!-- 未建档设备 -->
    <el-dialog v-model="withoutVisible" title="未建立校准档案的设备" width="620px">
      <el-table :data="withoutProfile" size="small" stripe empty-text="所有设备都已建立校准档案">
        <el-table-column prop="device_code" label="设备编码" width="160" />
        <el-table-column prop="device_name" label="设备名称" min-width="160" show-overflow-tooltip />
        <el-table-column prop="criticality" label="分级" width="80" align="center">
          <template #default="{ row }">{{ row.criticality || '—' }}</template>
        </el-table-column>
        <el-table-column label="操作" width="90" align="center">
          <template #default="{ row }">
            <el-button link type="primary" @click="startProfile(row)">建档</el-button>
          </template>
        </el-table-column>
      </el-table>
    </el-dialog>
  </div>
</template>

<script>
import { computed, onMounted, reactive, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { Plus, Refresh, Search } from '@element-plus/icons-vue'
import { ElMessage } from 'element-plus'
import api from '../api/auth'
import {
  createCalibrationRecord,
  getCalibrationProfile,
  listCalibrationProfiles,
  listCalibrationRecords,
  listDevicesWithoutProfile,
  saveCalibrationProfile,
} from '../api/calibration'
import { calibrationResultLabel } from '../utils/fieldLabels'

export default {
  name: 'CalibrationPage',
  components: { Plus, Refresh, Search },
  setup() {
    const rows = ref([])
    const withoutProfile = ref([])
    const loading = ref(false)
    // 导出 Excel（P2-6）
    const exporting = ref(false)
    const doExport = async () => {
      exporting.value = true
      try {
        const params = {}
        if (keyword.value) params.q = keyword.value
        if (onlyDue.value) params.due_days = 30
        const res = await api.get('/api/v1/calibration/profiles/export', {
          params, responseType: 'blob',
        })
        const disposition = res.headers['content-disposition'] || ''
        const match = disposition.match(/filename="?([^";]+)"?/i)
        const filename = match ? match[1] : '校准档案.xlsx'
        const blob = new Blob([res.data], {
          type: res.headers['content-type'] || 'application/octet-stream',
        })
        const url = URL.createObjectURL(blob)
        const a = document.createElement('a')
        a.href = url
        a.download = filename
        document.body.appendChild(a)
        a.click()
        document.body.removeChild(a)
        URL.revokeObjectURL(url)
        ElMessage.success('导出成功')
      } catch (e) {
        ElMessage.error('导出失败，请稍后重试')
      } finally {
        exporting.value = false
      }
    }
    const route = useRoute()
    const router = useRouter()
    const keyword = ref(String(route.query.q || ''))
    const onlyDue = ref(false)
    // 支持从仪表盘 «超期事项» 直达：/calibration?overdue=1
    const overdueOnly = ref(String(route.query.overdue || '') === '1')

    const isOverdueRow = (row) => {
      const diff = daysLeft(row.next_due_date)
      return diff !== null && diff < 0
    }
    // 逾期筛选在前端做，避免 onlyDue 的 30 天窗口把更早的逾期档案漏掉
    const displayRows = computed(() => (
      overdueOnly.value ? rows.value.filter(isOverdueRow) : rows.value
    ))

    const toggleOverdue = () => {
      const query = { ...route.query }
      if (overdueOnly.value) query.overdue = '1'
      else delete query.overdue
      router.replace({ path: route.path, query })
    }

    const profileVisible = ref(false)
    const profileSaving = ref(false)
    const profileDevice = ref(null)
    const profileForm = reactive({
      range_min: '',
      range_max: '',
      unit: '',
      tolerance: '',
      uncertainty: '',
      standard_asset_no: '',
      standard_valid_until: '',
      cycle_days: 365,
      last_calibrated_at: '',
      remark: '',
    })

    const recordsVisible = ref(false)
    const recordsLoading = ref(false)
    const recordSaving = ref(false)
    const recordDevice = ref(null)
    const records = ref([])
    const showRecordForm = ref(false)
    const recordForm = reactive({
      calibrated_at: '',
      calibration_type: '内校',
      result: '合格',
      certificate_no: '',
      valid_until: '',
      calibrated_by: '',
      error_deviation: '',
      standard_asset_no: '',
      standard_valid_until: '',
      remark: '',
    })

    const withoutVisible = ref(false)

    const daysLeft = (value) => {
      const today = new Date()
      today.setHours(0, 0, 0, 0)
      const due = new Date(value)
      if (Number.isNaN(due.getTime())) return null
      return Math.round((due - today) / 86400000)
    }

    const dueState = (value) => {
      const diff = daysLeft(value)
      if (diff === null) return { label: '—', type: 'info' }
      if (diff < 0) return { label: `逾期 ${-diff} 天`, type: 'danger' }
      if (diff <= 30) return { label: `${diff} 天后到期`, type: 'warning' }
      return { label: '正常', type: 'success' }
    }

    const resultType = (r) => ({ 合格: 'success', 限用: 'warning', 不合格: 'danger' }[r] || 'info')

    const dueSoonCount = computed(() => rows.value.filter((r) => {
      const diff = daysLeft(r.next_due_date)
      return diff !== null && diff >= 0 && diff <= 30
    }).length)

    const overdueCount = computed(() => rows.value.filter((r) => {
      const diff = daysLeft(r.next_due_date)
      return diff !== null && diff < 0
    }).length)

    const load = async () => {
      loading.value = true
      try {
        const params = {}
        if (keyword.value) params.q = keyword.value
        if (onlyDue.value) params.due_days = 30
        rows.value = await listCalibrationProfiles(params)
        withoutProfile.value = await listDevicesWithoutProfile()
      } catch (e) {
        ElMessage.error('加载校准档案失败')
      } finally {
        loading.value = false
      }
    }

    const fillProfileForm = (data) => {
      Object.assign(profileForm, {
        range_min: data?.range_min || '',
        range_max: data?.range_max || '',
        unit: data?.unit || '',
        tolerance: data?.tolerance || '',
        uncertainty: data?.uncertainty || '',
        standard_asset_no: data?.standard_asset_no || '',
        standard_valid_until: data?.standard_valid_until || '',
        cycle_days: data?.cycle_days ?? 365,
        last_calibrated_at: data?.last_calibrated_at || '',
        remark: data?.remark || '',
      })
    }

    const openProfile = async (row) => {
      profileDevice.value = row
      try {
        const detail = await getCalibrationProfile(row.device_id)
        fillProfileForm(detail)
      } catch {
        fillProfileForm(row)
      }
      profileVisible.value = true
    }

    const startProfile = (device) => {
      profileDevice.value = { device_id: device.id, device_code: device.device_code }
      fillProfileForm(null)
      withoutVisible.value = false
      profileVisible.value = true
    }

    const saveProfile = async () => {
      profileSaving.value = true
      try {
        await saveCalibrationProfile(profileDevice.value.device_id, {
          range_min: profileForm.range_min || null,
          range_max: profileForm.range_max || null,
          unit: profileForm.unit || null,
          tolerance: profileForm.tolerance || null,
          uncertainty: profileForm.uncertainty || null,
          standard_asset_no: profileForm.standard_asset_no || null,
          standard_valid_until: profileForm.standard_valid_until || null,
          cycle_days: profileForm.cycle_days || null,
          last_calibrated_at: profileForm.last_calibrated_at || null,
          remark: profileForm.remark || null,
        })
        ElMessage.success('校准档案已保存')
        profileVisible.value = false
        await load()
      } catch (e) {
        ElMessage.error(e.response?.data?.detail || '保存失败')
      } finally {
        profileSaving.value = false
      }
    }

    const loadRecords = async (deviceId) => {
      recordsLoading.value = true
      try {
        records.value = await listCalibrationRecords(deviceId)
      } catch {
        ElMessage.error('加载校准记录失败')
      } finally {
        recordsLoading.value = false
      }
    }

    const openRecords = (row) => {
      recordDevice.value = row
      showRecordForm.value = false
      Object.assign(recordForm, {
        calibrated_at: '',
        calibration_type: '内校',
        result: '合格',
        certificate_no: '',
        valid_until: '',
        calibrated_by: '',
        error_deviation: '',
        standard_asset_no: row.standard_asset_no || '',
        standard_valid_until: row.standard_valid_until || '',
        remark: '',
      })
      recordsVisible.value = true
      loadRecords(row.device_id)
    }

    const submitRecord = async () => {
      if (!recordForm.calibrated_at) {
        ElMessage.warning('请选择校准日期')
        return
      }
      if (!recordForm.calibrated_by) {
        ElMessage.warning('请填写执行人 / 校准机构')
        return
      }
      recordSaving.value = true
      try {
        await createCalibrationRecord(recordDevice.value.device_id, {
          calibrated_at: recordForm.calibrated_at,
          calibration_type: recordForm.calibration_type || null,
          result: recordForm.result,
          certificate_no: recordForm.certificate_no || null,
          valid_until: recordForm.valid_until || null,
          calibrated_by: recordForm.calibrated_by,
          standard_asset_no: recordForm.standard_asset_no || null,
          standard_valid_until: recordForm.standard_valid_until || null,
          error_deviation: recordForm.error_deviation || null,
          remark: recordForm.remark || null,
        })
        ElMessage.success('校准记录已保存，下次到期日已更新')
        showRecordForm.value = false
        recordForm.certificate_no = ''
        recordForm.valid_until = ''
        recordForm.error_deviation = ''
        recordForm.remark = ''
        await loadRecords(recordDevice.value.device_id)
        await load()
      } catch (e) {
        ElMessage.error(e.response?.data?.detail || '保存失败')
      } finally {
        recordSaving.value = false
      }
    }

    const openWithoutProfile = () => {
      withoutVisible.value = true
    }

    // 从提醒中心带 device=<id> 跳转时，定位并打开该设备的校准档案
    const applyDeviceFocus = async () => {
      const deviceParam = route.query.device
      if (deviceParam == null || deviceParam === '') return
      const wantedId = Number(deviceParam)
      if (!Number.isFinite(wantedId)) return
      const target = rows.value.find((r) => r.device_id === wantedId)
      if (target) {
        await openProfile(target)
        ElMessage.info(`已打开「${target.device_code}」的校准档案`)
      } else {
        ElMessage.warning('未找到该设备的校准档案，可能尚未建档')
      }
    }

    onMounted(async () => {
      await load()
      await applyDeviceFocus()
    })

    // 同一组件内由其他提醒再次跳转过来时重新定位
    watch(
      () => route.query.device,
      async () => {
        await applyDeviceFocus()
      },
    )

    return {
      rows, displayRows, withoutProfile, loading, keyword, onlyDue, overdueOnly,
      toggleOverdue, Search, exporting, doExport,
      dueSoonCount, overdueCount, dueState, resultType, calibrationResultLabel,
      profileVisible, profileSaving, profileDevice, profileForm,
      recordsVisible, recordsLoading, recordSaving, recordDevice, records,
      showRecordForm, recordForm, withoutVisible,
      load, openProfile, startProfile, saveProfile, openRecords, submitRecord,
      openWithoutProfile,
    }
  },
}
</script>

<style scoped>
.stat-grid {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 12px;
  margin-bottom: 16px;
}
.stat-card {
  background: #fff;
  border: 1px solid #EAECF0;
  border-radius: 10px;
  padding: 14px 16px;
  display: flex;
  flex-direction: column;
  gap: 4px;
}
.stat-value {
  font-size: 24px;
  font-weight: 700;
  color: #101828;
}
.stat-value.warning { color: #B54708; }
.stat-value.danger { color: #B42318; }
.stat-label {
  font-size: 12px;
  color: #667085;
}

.filter-bar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 12px;
}
.filter-bar-left {
  display: flex;
  align-items: center;
  gap: 12px;
  flex-wrap: wrap;
}
.filter-search { width: 260px; }

.due-cell {
  display: flex;
  align-items: center;
  gap: 6px;
}
/* 日期与到期标签都不断行，避免窄列把 2026-11-30 折成两行 */
.due-cell > span { white-space: nowrap; }
.due-cell :deep(.el-tag) { flex: 0 0 auto; white-space: nowrap; }
.row-meta { color: #98A2B3; }

.form-hint {
  font-size: 12px;
  color: #98A2B3;
  margin-top: -4px;
}

.records-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 10px;
}
.records-title {
  font-weight: 600;
  color: #344054;
}
.record-form {
  background: #F9FAFB;
  border: 1px solid #EAECF0;
  border-radius: 8px;
  padding: 12px 12px 0;
  margin-bottom: 14px;
}
.record-form-actions {
  padding-bottom: 12px;
}

@media (max-width: 900px) {
  .stat-grid { grid-template-columns: repeat(2, 1fr); }
}
</style>
