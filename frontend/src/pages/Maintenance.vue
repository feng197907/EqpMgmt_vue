<template>
  <div>
    <div class="page-header">
      <div class="page-header-left">
        <h1 class="page-title">维护管理</h1>
        <div class="device-picker">
          <span class="device-picker-label">当前设备</span>
          <el-select
            v-model="selectedDeviceId"
            filterable
            placeholder="请选择设备"
            style="width: 300px;"
            @update:model-value="handleDeviceChange"
          >
            <el-option
              v-for="device in deviceOptions"
              :key="device.id"
              :label="deviceOptionLabel(device)"
              :value="device.id"
            />
          </el-select>
        </div>
      </div>
      <div class="page-header-right">
        <el-button @click="openHistory">维护历史</el-button>
        <el-dropdown @command="handleExport">
          <el-button>
            导出 Excel<el-icon style="margin-left:4px;"><ArrowDown /></el-icon>
          </el-button>
          <template #dropdown>
            <el-dropdown-menu>
              <el-dropdown-item command="plans">维护计划</el-dropdown-item>
              <el-dropdown-item command="history">维护历史</el-dropdown-item>
              <el-dropdown-item command="repairs">维修记录</el-dropdown-item>
            </el-dropdown-menu>
          </template>
        </el-dropdown>
      </div>
    </div>

    <!-- 创建维护计划 -->
    <el-card style="margin-bottom:16px;">
      <template #header><strong>创建维护计划</strong></template>
      <el-form :inline="true">
        <el-form-item label="维护类型">
          <el-select v-model="form.maintenance_type" placeholder="选择类型" style="width:150px">
            <el-option label="预防性维护" value="preventive" />
            <el-option label="校准" value="calibration" />
            <el-option label="定期检查" value="inspection" />
            <el-option label="故障维修" value="corrective" />
          </el-select>
        </el-form-item>
        <el-form-item label="周期(天)">
          <el-input-number v-model="form.interval_days" :min="1" :max="365" controls-position="right" style="width:130px" />
        </el-form-item>
        <el-form-item label="下次到期">
          <el-date-picker
            v-model="form.next_due_date"
            type="date"
            value-format="YYYY-MM-DD"
            placeholder="选择日期"
            style="width:160px"
          />
          <span class="form-hint">按周期自动计算，可手动修改</span>
        </el-form-item>
        <el-form-item>
          <el-button type="primary" :loading="savingPlan" @click="createPlan">
            创建计划
          </el-button>
        </el-form-item>
      </el-form>
    </el-card>

    <!-- 维护计划列表 -->
    <el-card ref="plansCardRef" style="margin-bottom:16px;">
      <template #header>
        <strong>维护计划</strong>
        <el-tag v-if="currentPlanId" type="primary" size="small" effect="light" style="margin-left:12px;">
          当前计划：{{ currentPlanLabel }}
        </el-tag>
        <el-button size="small" style="float:right;" @click="loadAll">刷新</el-button>
      </template>
      <el-table :data="plans" stripe empty-text="暂无维护计划" :row-class-name="planRowClass">
        <el-table-column prop="id" label="ID" width="64" />
        <el-table-column prop="maintenance_type" label="类型" min-width="140">
          <template #default="{ row }">{{ maintTypeLabel(row.maintenance_type) }}</template>
        </el-table-column>
        <el-table-column prop="interval_days" label="周期(天)" width="100" />
        <el-table-column prop="next_due_date" label="下次到期" width="120" />
        <el-table-column prop="urgency" label="紧迫度" width="90">
          <template #default="{ row }">
            <el-tag :type="urgencyTagType(row.urgency)" size="small">
              {{ urgencyLabel(row.urgency) }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="252">
          <template #default="{ row }">
            <div class="plan-actions">
              <el-button size="small" @click="loadPlanRecords(row.id, true)">记录</el-button>
              <el-button size="small" type="primary" @click="fillRecordPlan(row.id)">
                新建记录
              </el-button>
              <el-button size="small" type="danger" plain @click="stopPlan(row)">
                停用
              </el-button>
            </div>
          </template>
        </el-table-column>
      </el-table>
    </el-card>

    <!-- 提交维护记录 -->
    <el-card ref="recordCardRef" style="margin-bottom:16px;">
      <template #header>
        <strong>提交维护记录</strong>
        <span style="margin-left:12px;color:#999;">当前计划：{{ currentPlanLabel }}（编号，非记录数）</span>
      </template>
      <el-alert
        v-if="currentPlanId"
        :title="`正在为 ${currentPlanLabel} 登记维护记录`"
        type="info"
        :closable="false"
        show-icon
        style="margin-bottom:12px;"
      />
      <el-form :inline="true">
        <el-form-item label="维护内容">
          <el-input ref="recordContentRef" v-model="recordForm.content" placeholder="维护内容" style="width: 260px;" />
        </el-form-item>
        <el-form-item label="结果">
          <el-select v-model="recordForm.result" style="width:160px;">
            <el-option label="合格" value="qualified" />
            <el-option label="待处理" value="pending" />
            <el-option label="不合格" value="unqualified" />
          </el-select>
        </el-form-item>
        <el-form-item label="备件">
          <el-input v-model="recordForm.parts_used" placeholder="可选" style="width: 180px;" />
        </el-form-item>
        <el-form-item>
          <el-button type="primary" :loading="savingRecord" @click="createRecord">
            提交记录
          </el-button>
        </el-form-item>
      </el-form>
    </el-card>

    <!-- 维护记录列表 -->
    <el-card style="margin-bottom:16px;">
      <template #header>
        <strong>维护记录</strong>
        <span v-if="currentPlanId" style="margin-left:12px;color:#999;">
          {{ currentPlanLabel }} · 共 {{ records.length }} 条记录
        </span>
      </template>
      <el-table :data="records" stripe empty-text="暂无维护记录">
        <el-table-column prop="id" label="ID" width="70" />
        <el-table-column prop="content" label="内容" />
        <el-table-column prop="result" label="结果" width="100">
          <template #default="{ row }">{{ resultLabel(row.result) }}</template>
        </el-table-column>
        <el-table-column prop="performed_by" label="执行人" width="120" />
        <el-table-column prop="performed_at" label="时间" width="140">
          <template #default="{ row }">{{ formatTime(row.performed_at) }}</template>
        </el-table-column>
      </el-table>
    </el-card>

    <!-- 维修记录 -->
    <el-card style="margin-bottom:16px;">
      <template #header><strong>维修记录</strong></template>
      <el-form :inline="true" style="margin-bottom:8px;">
        <el-form-item label="维修内容">
          <el-input v-model="repairForm.content" placeholder="维修内容" />
        </el-form-item>
        <el-form-item label="结果">
          <el-select v-model="repairForm.result" style="width:160px;">
            <el-option label="已修复" value="fixed" />
            <el-option label="待处理" value="pending" />
          </el-select>
        </el-form-item>
        <el-form-item label="备件">
          <el-input v-model="repairForm.parts_used" placeholder="可选" />
        </el-form-item>
        <el-form-item label="停机开始">
          <el-date-picker
            v-model="repairForm.downtime_start"
            type="datetime"
            value-format="YYYY-MM-DDTHH:mm:ss"
            placeholder="可选"
            style="width:190px;"
          />
        </el-form-item>
        <el-form-item label="恢复运行">
          <el-date-picker
            v-model="repairForm.downtime_end"
            type="datetime"
            value-format="YYYY-MM-DDTHH:mm:ss"
            placeholder="可选"
            style="width:190px;"
          />
        </el-form-item>
        <el-form-item label="故障类别">
          <el-select v-model="repairForm.fault_category" clearable placeholder="可选" style="width:140px;">
            <el-option label="机械" value="机械" />
            <el-option label="电气" value="电气" />
            <el-option label="控制系统" value="控制系统" />
            <el-option label="软件" value="软件" />
            <el-option label="其他" value="其他" />
          </el-select>
        </el-form-item>
        <el-form-item label="影响产线">
          <el-input v-model="repairForm.production_line" placeholder="可选" style="width:150px;" />
        </el-form-item>
        <el-form-item>
          <el-button type="warning" :loading="savingRepair" @click="createRepair">
            提交维修记录
          </el-button>
        </el-form-item>
      </el-form>
      <el-table :data="repairRecords" stripe empty-text="暂无维修记录">
        <el-table-column prop="id" label="ID" width="70" />
        <el-table-column prop="content" label="内容" />
        <el-table-column prop="result" label="结果" width="100">
          <template #default="{ row }">{{ resultLabel(row.result) }}</template>
        </el-table-column>
        <el-table-column prop="performed_by" label="执行人" width="120" />
        <el-table-column prop="performed_at" label="时间" width="140">
          <template #default="{ row }">{{ formatTime(row.performed_at) }}</template>
        </el-table-column>
      </el-table>
    </el-card>

    <!-- 设备可靠性（MTBF / MTTR） -->
    <el-card>
      <template #header>
        <div class="reliability-head">
          <strong>设备可靠性（MTBF / MTTR）</strong>
          <span class="reliability-device">当前设备：{{ deviceLabel }}</span>
          <div class="reliability-head-right">
            <el-select v-model="reliabilityDays" style="width:120px;" @change="loadReliability">
              <el-option label="近 30 天" :value="30" />
              <el-option label="近 90 天" :value="90" />
              <el-option label="近 180 天" :value="180" />
              <el-option label="近 365 天" :value="365" />
            </el-select>
            <el-button size="small" :loading="reliabilityLoading" @click="loadReliability">刷新</el-button>
          </div>
        </div>
      </template>

      <div class="rel-summary">
        <div class="rel-tile">
          <span class="rel-value">{{ relSummary.failure_count ?? 0 }}</span>
          <span class="rel-label">故障次数</span>
        </div>
        <div class="rel-tile">
          <span class="rel-value">{{ fmtHours(relSummary.downtime_hours) }}</span>
          <span class="rel-label">停机总时长(小时)</span>
        </div>
        <div class="rel-tile">
          <span class="rel-value">{{ fmtHours(relSummary.mttr_hours) }}</span>
          <span class="rel-label">MTTR 平均修复(小时)</span>
        </div>
        <div class="rel-tile">
          <span class="rel-value">{{ fmtHours(relSummary.mtbf_hours) }}</span>
          <span class="rel-label">MTBF 平均无故障(小时)</span>
        </div>
        <div class="rel-tile">
          <span class="rel-value" :class="availabilityClass(relSummary.availability)">
            {{ relSummary.availability == null ? '—' : relSummary.availability + '%' }}
          </span>
          <span class="rel-label">设备可用率</span>
        </div>
      </div>

      <p class="rel-note">
        口径：故障次数 = 窗口内维修记录数；停机时长按登记「停机开始 → 恢复运行」累加（未恢复按当前时间）；
        MTTR = 停机时长 ÷ 停机次数；MTBF =（窗口时长 − 停机时长）÷ 故障次数；可用率 =（窗口时长 − 停机时长）÷ 窗口时长。
      </p>

      <el-table
        :data="reliabilityRows"
        stripe
        size="small"
        v-loading="reliabilityLoading"
        empty-text="该窗口内暂无维修记录"
        @row-click="goDeviceReliability"
      >
        <el-table-column prop="device_code" label="设备编码" width="150" />
        <el-table-column prop="device_name" label="设备名称" min-width="150" show-overflow-tooltip />
        <el-table-column prop="criticality" label="关键性" width="80" align="center">
          <template #default="{ row }">{{ row.criticality || '—' }}</template>
        </el-table-column>
        <el-table-column prop="failure_count" label="故障次数" width="90" align="center" />
        <el-table-column label="停机(小时)" width="100" align="center">
          <template #default="{ row }">{{ fmtHours(row.downtime_hours) }}</template>
        </el-table-column>
        <el-table-column label="MTTR(小时)" width="110" align="center">
          <template #default="{ row }">{{ fmtHours(row.mttr_hours) }}</template>
        </el-table-column>
        <el-table-column label="MTBF(小时)" width="110" align="center">
          <template #default="{ row }">{{ fmtHours(row.mtbf_hours) }}</template>
        </el-table-column>
        <el-table-column label="可用率" width="100" align="center">
          <template #default="{ row }">
            <span :class="availabilityClass(row.availability)">
              {{ row.availability == null ? '—' : row.availability + '%' }}
            </span>
          </template>
        </el-table-column>
        <el-table-column label="主要故障类别" width="120" align="center">
          <template #default="{ row }">{{ row.top_fault_category || '—' }}</template>
        </el-table-column>
      </el-table>
    </el-card>

    <!-- 维护历史弹窗 -->
    <el-dialog v-model="historyVisible" title="维护历史" width="900px">
      <el-form :inline="true">
        <el-form-item label="类型">
          <el-select v-model="historyFilters.maintenance_type" placeholder="全部" clearable style="width:140px;">
            <el-option label="校准" value="calibration" />
            <el-option label="保养" value="preventive" />
            <el-option label="巡检" value="inspection" />
          </el-select>
        </el-form-item>
        <el-form-item label="年份">
          <el-select v-model="historyFilters.year" placeholder="全部" clearable style="width:110px;">
            <el-option v-for="y in years" :key="y" :label="y" :value="y" />
          </el-select>
        </el-form-item>
        <el-form-item>
          <el-button type="primary" @click="loadHistory">查询</el-button>
        </el-form-item>
      </el-form>
      <el-table :data="historyRows" stripe size="small" v-loading="historyLoading" empty-text="暂无维护历史">
        <el-table-column prop="id" label="ID" width="70" />
        <el-table-column prop="device_id" label="设备ID" width="90" />
        <el-table-column prop="maintenance_type" label="类型" width="110">
          <template #default="{ row }">{{ maintTypeLabel(row.maintenance_type) }}</template>
        </el-table-column>
        <el-table-column prop="content" label="内容" min-width="180" show-overflow-tooltip />
        <el-table-column prop="result" label="结果" width="90">
          <template #default="{ row }">{{ resultLabel(row.result) }}</template>
        </el-table-column>
        <el-table-column prop="performed_by" label="执行人" width="120" />
        <el-table-column prop="performed_at" label="执行时间" width="140">
          <template #default="{ row }">{{ formatTime(row.performed_at) }}</template>
        </el-table-column>
      </el-table>
    </el-dialog>
  </div>
</template>

<style scoped>
.device-picker {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-top: 4px;
}
.device-picker-label { font-size: 12px; color: var(--text-muted); white-space: nowrap; }
.form-hint { margin-left: 8px; font-size: 12px; color: var(--text-muted); white-space: nowrap; }

.plan-actions {
  display: flex;
  align-items: center;
  gap: 8px;
  white-space: nowrap;
}
.plan-actions :deep(.el-button + .el-button) {
  margin-left: 0;
}

/* 从提醒中心跳转时高亮命中的维护计划 */
:deep(.focused-plan-row > td.el-table__cell) {
  background: #ecf5ff !important;
}
:deep(.focused-plan-row:hover > td.el-table__cell) {
  background: #d9ecff !important;
}

/* 可靠性指标（MTBF / MTTR） */
.reliability-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
}
.reliability-device { font-size: 12px; color: var(--text-muted); margin-left: 12px; }
.reliability-head-right { display: flex; align-items: center; gap: 12px; }
.rel-summary {
  display: grid;
  grid-template-columns: repeat(5, 1fr);
  gap: 10px;
  margin-bottom: 10px;
}
.rel-tile {
  display: flex;
  flex-direction: column;
  gap: 3px;
  padding: 10px 12px;
  background: #F9FAFB;
  border: 1px solid #EAECF0;
  border-radius: 8px;
}
.rel-value { font-size: 20px; font-weight: 700; color: #101828; }
.rel-label { font-size: 12px; color: #667085; }
.rel-danger { color: #B42318; font-weight: 600; }
.rel-warning { color: #B54708; font-weight: 600; }
.rel-ok { color: #067647; font-weight: 600; }
.rel-note {
  margin: 0 0 12px;
  font-size: 12px;
  line-height: 1.6;
  color: #667085;
}

@media (max-width: 1100px) {
  .rel-summary { grid-template-columns: repeat(3, 1fr); }
  .reliability-head { flex-wrap: wrap; }
}
</style>

<script>
import { computed, nextTick, onMounted, reactive, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import { ArrowDown } from '@element-plus/icons-vue'
import { listDevices, getDevice } from '../api/devices'
import api from '../api/auth'
import { getDeviceReliability } from '../api/reliability'
import {
  listMaintenancePlans,
  createMaintenancePlan,
  deleteMaintenancePlan,
  createMaintenanceRecord,
  listMaintenanceRecords,
  createRepairRecord,
  listRepairRecords,
} from '../api/maintenance'
import {
  maintenanceTypeLabel as maintTypeLabel,
  maintenanceResultLabel as resultLabel,
  urgencyLabel,
} from '../utils/fieldLabels'
import { formatUtcTime } from '../utils/datetime'

export default {
  components: { ArrowDown },
  setup() {
    const route = useRoute()
    const router = useRouter()
    // 维护历史与导出
    const historyVisible = ref(false)
    const historyLoading = ref(false)
    const historyRows = ref([])
    const historyFilters = reactive({ maintenance_type: '', year: null })
    const years = [new Date().getFullYear(), new Date().getFullYear() - 1, new Date().getFullYear() - 2]

    const devices = ref([])
    const selectedDeviceId = ref(null)
    // selectedDeviceId 会被 el-select 的 v-model 先更新，不能用它判断“是否真的换了设备”。
    // loadedDeviceId 记录上一次真正加载完成的数据所属设备，用它做切换防抖判断。
    const loadedDeviceId = ref(null)
    let loadSeq = 0
    let deviceDetailSeq = 0
    const plans = ref([])
    const records = ref([])
    const repairRecords = ref([])
    const currentPlanId = ref(null)
    const focusedPlanId = ref(null)
    const plansCardRef = ref(null)
    const savingPlan = ref(false)
    const savingRecord = ref(false)
    const savingRepair = ref(false)
    const form = reactive({
      maintenance_type: 'preventive',
      interval_days: 30,
      next_due_date: '',
    })
    const recordForm = reactive({ content: '', result: 'qualified', parts_used: '' })
    const repairForm = reactive({
      content: '',
      result: 'fixed',
      parts_used: '',
      downtime_start: '',
      downtime_end: '',
      fault_category: '',
      production_line: '',
    })

    // 周期(天)变化时，自动把下次到期日设为「今天 + 周期」。
    // 用本地日期拼接，避免 toISOString() 按 UTC 取日期导致差一天。
    const formatLocalDate = (date) => {
      const pad = (n) => String(n).padStart(2, '0')
      return `${date.getFullYear()}-${pad(date.getMonth() + 1)}-${pad(date.getDate())}`
    }
    const autoSetNextDueDate = () => {
      const days = Number(form.interval_days)
      if (!Number.isFinite(days) || days < 1 || days > 365) return
      const date = new Date()
      date.setHours(0, 0, 0, 0)
      date.setDate(date.getDate() + days)
      form.next_due_date = formatLocalDate(date)
    }
    watch(() => form.interval_days, autoSetNextDueDate)

    const parseDeviceId = (value) => {
      const id = Number(value)
      return Number.isFinite(id) && id > 0 ? id : null
    }
    // 兼容三种入口：提醒中心的 /maintenance/:deviceId、设备详情的 ?device_id=、
    // 以及页面内下拉切换。selectedDeviceId 是当前页面的唯一准据。
    const routeDeviceId = () =>
      parseDeviceId(route.params.deviceId || route.query.device_id || route.query.device)

    const deviceId = computed(() => parseDeviceId(selectedDeviceId.value) || 0)
    const deviceOptionLabel = (device) =>
      device.device_code
        ? `${device.device_code} - ${device.device_name || ''}`.replace(/\s+$/, '')
        : `#${device.id}`
    const deviceLabel = computed(() => {
      const item = currentDevice.value?.id === deviceId.value
        ? currentDevice.value
        : devices.value.find((d) => d.id === deviceId.value)
      return item ? deviceOptionLabel(item) : (deviceId.value ? '设备加载中…' : '未选择')
    })
    // 当前选中的计划：显示编号+类型，避免"15"被误读成记录条数
    const currentPlanLabel = computed(() => {
      if (!currentPlanId.value) return '未选择'
      const p = plans.value.find((x) => x.id === currentPlanId.value)
      return p
        ? `#${p.id} ${maintTypeLabel(p.maintenance_type)}`
        : `#${currentPlanId.value}`
    })

    // 高亮始终跟随“当前计划”：提醒中心跳转会先选中目标计划，
    // 用户点“记录/新建记录”切换计划后，高亮也必须同步移动。
    const planRowClass = ({ row }) => (currentPlanId.value === row.id ? 'focused-plan-row' : '')

    const urgencyTagType = (u) =>
      ({ success: 'success', warning: 'warning', danger: 'danger', info: 'info' }[u] || 'info')
    // 后端返回 ISO 时间（2025-12-04T15:30:00），列表只显示到分钟
    // 后端存的是 UTC 时间，按本地时区显示，避免差 8 小时
    const formatTime = (v) => formatUtcTime(v)

    const loadDevices = async () => {
      // 下拉框需要包含停用/维修中的设备：这类设备仍可能有历史维护计划，
      // 从提醒中心或设备详情进入时也必须能显示并继续切换。
      devices.value = await listDevices({ show_inactive: true })
    }

    // 当前设备详情可能未出现在列表接口结果中（停用/维修中），合并进下拉选项避免选中后空白。
    const currentDevice = ref(null)
    const deviceOptions = computed(() => {
      const map = new Map()
      devices.value.forEach((d) => map.set(Number(d.id), d))
      if (currentDevice.value?.id) map.set(Number(currentDevice.value.id), currentDevice.value)
      return Array.from(map.values()).sort((a, b) =>
        String(a.device_code || '').localeCompare(String(b.device_code || ''))
      )
    })

    // 用户主动切换设备：清掉上一台设备的计划/记录状态，再把 URL 同步到新设备。
    // 不依赖路由 watcher：从提醒中心带 plan 参数进入时也要立刻按新设备加载全部计划。
    const handleDeviceChange = async (deviceIdValue) => {
      const nextId = parseDeviceId(deviceIdValue)
      if (!nextId || nextId === loadedDeviceId.value) return
      currentDevice.value = null
      currentPlanId.value = null
      focusedPlanId.value = null
      plans.value = []
      records.value = []
      repairRecords.value = []
      // 让仍在飞行中的旧设备请求失效，避免它回来后覆盖新设备数据
      loadedDeviceId.value = null
      loadSeq += 1
      const query = { ...route.query }
      delete query.plan
      delete query.device_id
      delete query.device
      await router.replace({ path: `/maintenance/${nextId}`, query })
      // 路由 watcher 可能重复触发；loadSeq/deviceDetailSeq 会保证只有最后一次结果生效
      await loadCurrentDevice()
      await loadAll()
      loadReliability()
    }

    // 顶部当前设备名称：路由带进来的设备可能是停用/维修中的非 active 设备，
    // 不在 listDevices() 结果里。用单设备接口按 ID 精确获取，避免显示「未选择」。
    const loadCurrentDevice = async () => {
      const targetId = deviceId.value
      const token = ++deviceDetailSeq
      if (!targetId) {
        currentDevice.value = null
        return
      }
      try {
        const item = await getDevice(targetId)
        if (token === deviceDetailSeq) currentDevice.value = item
      } catch (e) {
        if (token === deviceDetailSeq) currentDevice.value = null
      }
    }

    // 从提醒中心带 plan=<id> 跳转时，定位并选中该计划
    const applyPlanFocus = async (targetDeviceId) => {
      const planParam = route.query.plan
      const wantedId = planParam != null && planParam !== '' ? Number(planParam) : null
      const target = wantedId != null && Number.isFinite(wantedId)
        ? plans.value.find((p) => p.id === wantedId)
        : null
      if (target) {
        focusedPlanId.value = target.id
        currentPlanId.value = target.id
        records.value = await listMaintenanceRecords(targetDeviceId, target.id)
        await nextTick()
        const cardEl = plansCardRef.value?.$el
        if (cardEl?.scrollIntoView) {
          cardEl.scrollIntoView({ behavior: 'smooth', block: 'start' })
        }
        ElMessage.info(`已定位到提醒对应的「${maintTypeLabel(target.maintenance_type)}」计划 #${target.id}`)
        return true
      }
      if (wantedId != null) {
        ElMessage.warning(`该计划（ID ${planParam}）不存在或已被停用，当前展示设备的其他计划`)
      }
      focusedPlanId.value = null
      return false
    }

    const loadAll = async () => {
      const targetId = deviceId.value
      if (!targetId) return
      const token = ++loadSeq
      const fetchedPlans = await listMaintenancePlans(targetId)
      const fetchedRepairs = await listRepairRecords(targetId)
      // 切换设备期间旧请求返回时直接丢弃，避免旧设备数据覆盖当前设备
      if (token !== loadSeq) return
      plans.value = fetchedPlans
      repairRecords.value = fetchedRepairs
      loadedDeviceId.value = targetId
      // 提醒中心跳转：优先定位 query.plan 指定的计划；否则默认第一条
      const focused = await applyPlanFocus(targetId)
      if (token !== loadSeq) return
      if (!focused) {
        if (!currentPlanId.value || !plans.value.some((p) => p.id === currentPlanId.value)) {
          currentPlanId.value = plans.value.length ? plans.value[0].id : null
        }
        if (currentPlanId.value) {
          const fetchedRecords = await listMaintenanceRecords(targetId, currentPlanId.value)
          if (token !== loadSeq) return
          records.value = fetchedRecords
        } else {
          records.value = []
        }
      }
    }

    const createPlan = async () => {
      if (!deviceId.value) {
        ElMessage.warning('请选择设备')
        return
      }
      if (!form.next_due_date) {
        ElMessage.warning('请选择下次到期日期')
        return
      }
      if (!form.interval_days || form.interval_days < 1 || form.interval_days > 365) {
        ElMessage.warning('周期需在 1–365 天之间')
        return
      }
      // 同一设备同一类型只允许有一条有效计划，提前拦下来免得跑一趟接口
      const dup = plans.value.find((p) => p.maintenance_type === form.maintenance_type)
      if (dup) {
        ElMessage.warning(
          `已有「${maintTypeLabel(dup.maintenance_type)}」计划（ID ${dup.id}，到期 ${dup.next_due_date}），` +
          '请修改或先停用'
        )
        return
      }
      savingPlan.value = true
      try {
        await createMaintenancePlan(deviceId.value, {
          device_id: deviceId.value,
          ...form,
        })
        await loadAll()
        ElMessage.success('维护计划已创建')
      } catch (e) {
        const d = e.response?.data?.detail
        ElMessage.error(typeof d === 'string' ? d : '创建失败，请检查填写内容')
      } finally {
        savingPlan.value = false
      }
    }

    const stopPlan = async (row) => {
      try {
        await ElMessageBox.confirm(
          `停用「${maintTypeLabel(row.maintenance_type)}」计划后不再参与到期提醒，` +
          '同类型可以重新创建，已登记的历史记录会保留。',
          '确认停用计划？',
          { type: 'warning', confirmButtonText: '停用', cancelButtonText: '取消' },
        )
      } catch (e) {
        return
      }
      try {
        await deleteMaintenancePlan(deviceId.value, row.id)
        await loadAll()
        ElMessage.success('计划已停用，可重新创建同类型计划')
      } catch (e) {
        ElMessage.error(e.response?.data?.detail || '停用失败')
      }
    }

    const recordCardRef = ref(null)
    const recordContentRef = ref(null)

    const fillRecordPlan = async (planId) => {
      currentPlanId.value = planId
      // 切换计划时同步加载该计划下的记录，避免列表停留在上一条计划或显示为空
      await loadPlanRecords(planId)

      // 滚动到「提交维护记录」表单并聚焦维护内容输入框，
      // 让「新建记录」按钮真正起到“开始给这条计划登记记录”的作用。
      await nextTick()
      const cardEl = recordCardRef.value?.$el
      if (cardEl?.scrollIntoView) {
        cardEl.scrollIntoView({ behavior: 'smooth', block: 'center' })
      }
      // Element Plus 的 el-input 实例暴露 focus()
      recordContentRef.value?.focus?.()

      // 校准类计划登记的是“维护记录”语义偏弱，单独提示更准确
      const plan = plans.value.find((x) => x.id === planId)
      if (plan?.maintenance_type === 'calibration') {
        ElMessage.warning(
          `#${planId} 是校准计划，此处登记的是维护记录；校准证书/结果请到「校准管理」页维护`,
        )
      } else {
        ElMessage({
          message: `已选择 ${currentPlanLabel.value}，请在下方填写维护内容后提交`,
          type: 'success',
          duration: 4000,
          showClose: true,
        })
      }
    }

    const loadPlanRecords = async (planId, notify = false) => {
      currentPlanId.value = planId
      records.value = await listMaintenanceRecords(deviceId.value, planId)
      if (notify) {
        ElMessage({
          message: `已切换到 ${currentPlanLabel.value}，下方仅显示该计划的维护记录`,
          type: 'success',
          duration: 4000,
          showClose: true,
        })
      }
    }

    const createRecord = async () => {
      if (!currentPlanId.value) {
        ElMessage.warning('请选择维护计划')
        return
      }
      if (!recordForm.content || !recordForm.content.trim()) {
        ElMessage.warning('请填写维护内容')
        return
      }
      savingRecord.value = true
      try {
        // 用接口返回的记录对象作为准据：先刷新列表，再把新记录兜底插入，
        // 避免二次查询的时序/缓存问题导致"提交成功却看不到记录"。
        const created = await createMaintenanceRecord(
          deviceId.value, currentPlanId.value, { ...recordForm }
        )
        await loadAll()
        await loadPlanRecords(currentPlanId.value)
        if (created && created.id && !records.value.some((r) => r.id === created.id)) {
          records.value.unshift(created)
        }
        recordForm.content = ''
        ElMessage.success('维护记录已提交')
      } catch (e) {
        const detail = e.response?.data?.detail
        ElMessage.error(
          typeof detail === 'string' ? detail : (detail || '提交失败，请检查是否具备提交权限')
        )
      } finally {
        savingRecord.value = false
      }
    }

    const createRepair = async () => {
      savingRepair.value = true
      try {
        await createRepairRecord(deviceId.value, {
          content: repairForm.content,
          result: repairForm.result,
          parts_used: repairForm.parts_used || null,
          downtime_start: repairForm.downtime_start || null,
          downtime_end: repairForm.downtime_end || null,
          fault_category: repairForm.fault_category || null,
          production_line: repairForm.production_line || null,
        })
        repairRecords.value = await listRepairRecords(deviceId.value)
        // 已修复的维修记录会自动推进故障维修计划的下次到期日，刷新计划以消除逾期状态
        await loadAll()
        ElMessage.success('维修记录已提交')
      } catch (e) {
        ElMessage.error(e.response?.data?.detail || '提交失败')
      } finally {
        savingRepair.value = false
      }
    }

    // ── 设备可靠性（MTBF / MTTR） ────────────────────────────
    const reliabilityDays = ref(180)
    const reliabilityLoading = ref(false)
    const reliabilityRows = ref([])
    const relSummary = ref({})

    const fmtHours = (v) => (v == null ? '—' : Number(v).toFixed(1))
    const availabilityClass = (v) => {
      if (v == null) return ''
      if (v < 95) return 'rel-danger'
      if (v < 98.5) return 'rel-warning'
      return 'rel-ok'
    }
    // 只统计当前设备：改用单设备接口，顶部指标块与明细表都来自同一台设备
    const loadReliability = async () => {
      if (!deviceId.value) return
      reliabilityLoading.value = true
      try {
        const item = await getDeviceReliability(deviceId.value, { days: reliabilityDays.value })
        relSummary.value = item || {}
        reliabilityRows.value = item ? [item] : []
      } catch (e) {
        relSummary.value = {}
        reliabilityRows.value = []
        ElMessage.error('加载可靠性指标失败')
      } finally {
        reliabilityLoading.value = false
      }
    }
    const goDeviceReliability = (row) => {
      router.push({
        path: `/devices/${row.device_id}`,
        query: { tab: 'reliability', days: reliabilityDays.value },
      })
    }

    const openHistory = () => {
      historyVisible.value = true
      loadHistory()
    }
    const loadHistory = async () => {
      historyLoading.value = true
      try {
        const params = {}
        if (deviceId.value) params.device_id = deviceId.value
        if (historyFilters.maintenance_type) params.maintenance_type = historyFilters.maintenance_type
        if (historyFilters.year) params.year = historyFilters.year
        const res = await api.get('/api/v1/maintenance-export/history-rows', { params })
        historyRows.value = Array.isArray(res.data) ? res.data : []
      } catch (e) {
        ElMessage.error('加载维护历史失败')
      } finally {
        historyLoading.value = false
      }
    }
    const handleExport = async (command) => {
      try {
        const params = {}
        if (deviceId.value) params.device_id = deviceId.value
        if (command === 'history') {
          if (historyFilters.maintenance_type) params.maintenance_type = historyFilters.maintenance_type
          if (historyFilters.year) params.year = historyFilters.year
        }
        const res = await api.get(`/api/v1/maintenance-export/${command}`, {
          params, responseType: 'blob',
        })
        const blob = new Blob([res.data], { type: res.headers['content-type'] || 'application/octet-stream' })
        const url = URL.createObjectURL(blob)
        const disposition = res.headers['content-disposition'] || ''
        const match = disposition.match(/filename="?([^";]+)"?/)
        const a = document.createElement('a')
        a.href = url
        a.download = match ? match[1] : `${command}.xlsx`
        document.body.appendChild(a)
        a.click()
        document.body.removeChild(a)
        URL.revokeObjectURL(url)
        ElMessage.success('导出成功')
      } catch (e) {
        ElMessage.error('导出失败')
      }
    }

    // 设备或提醒指定的计划变化时，重新加载并定位（同一组件内跳转不会重新 mount）
    watch(
      () => [route.params.deviceId, route.query.device_id, route.query.device, route.query.plan],
      async () => {
        const nextId = routeDeviceId()
        if (nextId && nextId !== deviceId.value) {
          selectedDeviceId.value = nextId
          currentDevice.value = null
          currentPlanId.value = null
          records.value = []
        }
        focusedPlanId.value = null
        await loadCurrentDevice()
        await loadAll()
        loadReliability()
      },
    )

    onMounted(async () => {
      // 默认到期日按周期自动计算（今天 + 周期）
      autoSetNextDueDate()
      await loadDevices()
      selectedDeviceId.value = routeDeviceId() || devices.value[0]?.id || null
      await loadCurrentDevice()
      await loadAll()
      loadReliability()
    })

    return {
      selectedDeviceId, deviceOptions, deviceOptionLabel, handleDeviceChange,
      deviceLabel, plans, records, repairRecords, currentPlanId, currentPlanLabel,
      focusedPlanId, plansCardRef, planRowClass,
      recordCardRef, recordContentRef,
      form, recordForm, repairForm,
      savingPlan, savingRecord, savingRepair,
      historyVisible, historyLoading, historyRows, historyFilters, years,
      reliabilityDays, reliabilityLoading, reliabilityRows, relSummary,
      fmtHours, availabilityClass, loadReliability, goDeviceReliability,
      maintTypeLabel, urgencyLabel, urgencyTagType, resultLabel, formatTime,
      createPlan, stopPlan, fillRecordPlan, loadPlanRecords, createRecord,
      createRepair, loadAll, openHistory, loadHistory, handleExport,
    }
  },
}
</script>
