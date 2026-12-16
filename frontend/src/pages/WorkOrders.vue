<template>
  <div class="work-orders-page">
    <div class="page-header">
      <div class="page-header-left">
        <h1 class="page-title">维护工单</h1>
        <p class="page-subtitle">按检查项逐项执行，验收后闭环</p>
      </div>
      <div class="page-header-right">
        <el-button @click="load" :loading="loading">
          <el-icon><Refresh /></el-icon>
        </el-button>
        <el-button type="primary" @click="openCreate">
          <el-icon style="margin-right:4px;"><Plus /></el-icon>新建工单
        </el-button>
      </div>
    </div>

    <div class="stat-grid">
      <button type="button" class="stat-card stat-card--click" @click="filterByStatus('pending')">
        <span class="stat-value">{{ counts.pending }}</span>
        <span class="stat-label">待开始</span>
      </button>
      <button type="button" class="stat-card stat-card--click" @click="filterByStatus('in_progress')">
        <span class="stat-value warning">{{ counts.in_progress }}</span>
        <span class="stat-label">进行中</span>
      </button>
      <button type="button" class="stat-card stat-card--click" @click="filterByStatus('pending_accept')">
        <span class="stat-value">{{ counts.pending_accept }}</span>
        <span class="stat-label">待验收</span>
      </button>
      <button type="button" class="stat-card stat-card--click" @click="filterOverdue">
        <span class="stat-value danger">{{ counts.overdue }}</span>
        <span class="stat-label">已逾期</span>
      </button>
    </div>

    <div class="filter-bar">
      <div class="filter-bar-left">
        <el-select v-model="statusFilter" clearable placeholder="全部状态" style="width:150px;" @change="load">
          <el-option label="待开始" value="pending" />
          <el-option label="进行中" value="in_progress" />
          <el-option label="待验收" value="pending_accept" />
          <el-option label="已完成" value="completed" />
          <el-option label="已取消" value="cancelled" />
        </el-select>
        <el-checkbox v-model="onlyOpen" @change="load">只看未完成</el-checkbox>
        <el-checkbox v-model="overdueOnly" @change="load">只看逾期</el-checkbox>
      </div>
    </div>

    <el-card :body-style="{ padding: 0 }">
      <el-table :data="orders" v-loading="loading" stripe empty-text="暂无工单">
        <el-table-column prop="id" label="#" width="64" align="center">
          <template #default="{ row }"><span class="row-id">#{{ row.id }}</span></template>
        </el-table-column>
        <el-table-column prop="device_code" label="设备编码" width="140" />
        <el-table-column label="关联计划" min-width="200" show-overflow-tooltip>
          <template #default="{ row }">
            <span v-if="row.plan_label" class="plan-link">{{ row.plan_label }}</span>
            <span v-else class="row-meta">—</span>
          </template>
        </el-table-column>
        <el-table-column prop="title" label="工单" min-width="200" show-overflow-tooltip />
        <el-table-column prop="assignee" label="负责人" width="110">
          <template #default="{ row }">{{ row.assignee || '未指派' }}</template>
        </el-table-column>
        <el-table-column label="进度" width="110" align="center">
          <template #default="{ row }">{{ row.done_count }}/{{ row.item_count }}</template>
        </el-table-column>
        <el-table-column label="截止日" width="120">
          <template #default="{ row }">
            <span :class="{ 'text-danger': row.is_overdue }">{{ row.due_date || '—' }}</span>
          </template>
        </el-table-column>
        <el-table-column label="状态" width="130" align="center">
          <template #default="{ row }">
            <el-tag :type="statusType(row.status)" size="small">{{ statusLabel(row.status) }}</el-tag>
            <el-tag v-if="row.is_overdue" type="danger" size="small" style="margin-left:4px;">逾期</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="结果" width="90" align="center">
          <template #default="{ row }">
            <span v-if="row.result" :class="row.result === '合格' ? 'text-success' : 'text-danger'">
              {{ row.result }}
            </span>
            <span v-else class="row-meta">—</span>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="150" fixed="right" align="center">
          <template #default="{ row }">
            <el-button size="small" type="primary" plain @click="openDetail(row)" style="padding:4px 8px;">
              {{ row.status === 'pending' ? '开始执行' : row.status === 'in_progress' ? '录入结果' : '查看' }}
            </el-button>
          </template>
        </el-table-column>
      </el-table>
    </el-card>

    <!-- 新建工单 -->
    <el-dialog v-model="createVisible" title="新建维护工单" width="560px" :close-on-click-modal="false">
      <el-form label-position="top">
        <el-row :gutter="14">
          <el-col :span="24">
            <el-form-item label="设备" required>
              <el-select v-model="createForm.device_id" filterable placeholder="搜索设备编码或名称" style="width:100%;">
                <el-option
                  v-for="d in devices"
                  :key="d.id"
                  :label="`${d.device_code} ${d.device_name || ''}`"
                  :value="d.id"
                />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="24">
            <el-form-item label="关联维护计划">
              <el-select
                v-model="createForm.plan_id"
                clearable
                filterable
                placeholder="可选，选择后自动带出计划到期日"
                style="width:100%;"
              >
                <el-option
                  v-for="p in plans"
                  :key="p.id"
                  :label="`#${p.id} ${maintenanceTypeLabel(p.maintenance_type)} · 下次到期 ${p.next_due_date}`"
                  :value="p.id"
                />
              </el-select>
              <div v-if="createForm.plan_id" class="form-hint">截止日期已按计划到期日自动填入，可手动修改</div>
            </el-form-item>
          </el-col>
          <el-col :span="24">
            <el-form-item label="检查项模板">
              <el-select v-model="createForm.template_id" clearable placeholder="默认使用预防性维护检查表" style="width:100%;">
                <el-option
                  v-for="t in templates"
                  :key="t.id"
                  :label="`${t.name}（${t.item_count} 项）`"
                  :value="t.id"
                />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="24">
            <el-form-item label="工单标题">
              <el-input v-model="createForm.title" placeholder="不填则使用模板名称" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="负责人">
              <el-input v-model="createForm.assignee" placeholder="执行人姓名" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="截止日期">
              <el-date-picker
                v-model="createForm.due_date"
                type="date"
                value-format="YYYY-MM-DD"
                placeholder="选择日期"
                style="width:100%;"
              />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="优先级">
              <el-select v-model="createForm.priority" style="width:100%;">
                <el-option label="低" value="low" />
                <el-option label="普通" value="normal" />
                <el-option label="高" value="high" />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="24">
            <el-form-item label="备注">
              <el-input v-model="createForm.remark" type="textarea" :rows="2" />
            </el-form-item>
          </el-col>
        </el-row>
      </el-form>
      <template #footer>
        <el-button @click="createVisible = false">取消</el-button>
        <el-button type="primary" :loading="creating" @click="submitCreate">创建工单</el-button>
      </template>
    </el-dialog>

    <!-- 工单执行 / 详情 -->
    <el-dialog
      v-model="detailVisible"
      :title="current ? `工单 #${current.id} - ${current.device_code}` : '工单'"
      width="820px"
      :close-on-click-modal="false"
    >
      <div v-if="current" class="order-head">
        <div class="order-head-item">
          <span class="label">状态</span>
          <el-tag :type="statusType(current.status)" size="small">{{ statusLabel(current.status) }}</el-tag>
        </div>
        <div class="order-head-item">
          <span class="label">关联计划</span>
          <span>{{ current.plan_label || '无' }}</span>
        </div>
        <div class="order-head-item">
          <span class="label">负责人</span>
          <span>{{ current.assignee || '未指派' }}</span>
        </div>
        <div class="order-head-item">
          <span class="label">截止</span>
          <span :class="{ 'text-danger': current.is_overdue }">{{ current.due_date || '—' }}</span>
        </div>
        <div class="order-head-item">
          <span class="label">结果</span>
          <span>{{ current.result || '—' }}</span>
        </div>
      </div>

      <el-table :data="execItems" size="small" stripe class="exec-table">
        <el-table-column label="#" width="50" align="center">
          <template #default="{ row }">{{ row.seq }}</template>
        </el-table-column>
        <el-table-column label="检查项" min-width="260">
          <template #default="{ row }">
            <span>{{ row.requirement }}</span>
            <el-tag v-if="row.is_critical" type="danger" size="small" style="margin-left:6px;">关键</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="结果" width="230">
          <template #default="{ row }">
            <el-radio-group
              v-model="row.result"
              size="small"
              :disabled="!editable"
            >
              <el-radio-button value="pass">合格</el-radio-button>
              <el-radio-button value="fail">不合格</el-radio-button>
              <el-radio-button value="na">不适用</el-radio-button>
            </el-radio-group>
          </template>
        </el-table-column>
        <el-table-column label="备注" min-width="200">
          <template #default="{ row }">
            <el-input
              v-model="row.remark"
              size="small"
              :disabled="!editable"
              :placeholder="row.result === 'fail' ? '不合格必填' : '可选'"
            />
          </template>
        </el-table-column>
      </el-table>

      <div v-if="current?.remark" class="order-remark">备注：{{ current.remark }}</div>

      <template #footer>
        <el-button @click="detailVisible = false">关闭</el-button>
        <el-button
          v-if="current?.status === 'pending'"
          type="primary"
          :loading="acting"
          @click="doStart"
        >开始执行</el-button>
        <el-button
          v-if="current?.status === 'in_progress'"
          type="primary"
          :loading="acting"
          @click="doSave"
        >保存结果</el-button>
        <el-button
          v-if="current?.status === 'in_progress'"
          type="success"
          :loading="acting"
          @click="doSubmit"
        >提交验收</el-button>
        <el-button
          v-if="current?.status === 'pending_accept'"
          type="success"
          :loading="acting"
          @click="doAccept"
        >验收通过</el-button>
        <el-button
          v-if="current && !['completed', 'cancelled'].includes(current.status)"
          type="danger"
          plain
          @click="doCancel"
        >取消工单</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script>
import { computed, onMounted, reactive, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { Plus, Refresh } from '@element-plus/icons-vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { listDevices } from '../api/devices'
import { listMaintenancePlans } from '../api/maintenance'
import {
  acceptWorkOrder,
  cancelWorkOrder,
  createWorkOrder,
  executeWorkOrder,
  getWorkOrder,
  getWorkOrderStats,
  listWorkOrderTemplates,
  listWorkOrders,
  startWorkOrder,
  submitWorkOrder,
} from '../api/work_orders'
import { maintenanceTypeLabel, workOrderStatusLabel as statusLabel } from '../utils/fieldLabels'

export default {
  name: 'WorkOrdersPage',
  components: { Plus, Refresh },
  setup() {
    const orders = ref([])
    const devices = ref([])
    const templates = ref([])
    const plans = ref([])
    const loading = ref(false)
    const route = useRoute()
    const router = useRouter()
    const statusFilter = ref('')
    const onlyOpen = ref(false)
    // 支持从仪表盘 «超期事项» 直接带着筛选进来：/work-orders?overdue=1
    const overdueOnly = ref(String(route.query.overdue || '') === '1')
    // 卡片统计走全量接口，避免被当前筛选/条数上限截断成 0
    const stats = ref({ pending: 0, in_progress: 0, pending_accept: 0, overdue: 0 })

    const createVisible = ref(false)
    const creating = ref(false)
    const createForm = reactive({
      device_id: null,
      plan_id: null,
      template_id: null,
      title: '',
      assignee: '',
      due_date: '',
      priority: 'normal',
      remark: '',
    })

    const detailVisible = ref(false)
    const current = ref(null)
    const execItems = ref([])
    const acting = ref(false)

    const editable = computed(() => current.value?.status === 'in_progress')

    const counts = computed(() => ({
      pending: stats.value.pending || 0,
      in_progress: stats.value.in_progress || 0,
      pending_accept: stats.value.pending_accept || 0,
      overdue: stats.value.overdue || 0,
    }))

    const loadStats = async () => {
      try {
        stats.value = await getWorkOrderStats()
      } catch {
        /* 统计失败不阻塞列表 */
      }
    }

    // 统计卡点击：按状态筛选；再点一次同状态则取消
    const filterByStatus = (status) => {
      overdueOnly.value = false
      statusFilter.value = statusFilter.value === status ? '' : status
      syncQuery()
      load()
    }
    const filterOverdue = () => {
      overdueOnly.value = !overdueOnly.value
      if (overdueOnly.value) statusFilter.value = ''
      syncQuery()
      load()
    }
    // 把筛选同步到地址栏，便于从仪表盘跳转后刷新/分享
    const syncQuery = () => {
      const query = { ...route.query }
      if (overdueOnly.value) query.overdue = '1'
      else delete query.overdue
      if (statusFilter.value) query.status = statusFilter.value
      else delete query.status
      router.replace({ path: route.path, query })
    }

    const statusType = (s) => ({
      pending: 'info',
      in_progress: 'primary',
      pending_accept: 'warning',
      completed: 'success',
      cancelled: 'info',
    }[s] || 'info')

    const load = async () => {
      loading.value = true
      try {
        const params = {}
        if (statusFilter.value) params.status = statusFilter.value
        if (onlyOpen.value) params.include_closed = false
        if (overdueOnly.value) params.overdue = true
        orders.value = await listWorkOrders(params)
      } catch {
        ElMessage.error('加载工单失败')
      } finally {
        loading.value = false
        loadStats()
      }
    }

    const loadOptions = async () => {
      try {
        const [deviceList, templateList] = await Promise.all([
          listDevices(),
          listWorkOrderTemplates(),
        ])
        devices.value = deviceList
        templates.value = templateList
      } catch {
        /* 下拉加载失败不阻塞列表 */
      }
    }

    let planLoadSeq = 0
    // 切换设备时刷新可选计划，并清掉上一台设备的关联与自动带出的截止日
    watch(
      () => createForm.device_id,
      async (deviceId) => {
        const seq = ++planLoadSeq
        createForm.plan_id = null
        createForm.due_date = ''
        plans.value = []
        if (!deviceId) return
        try {
          const rows = await listMaintenancePlans(deviceId)
          if (seq === planLoadSeq) plans.value = rows
        } catch {
          if (seq === planLoadSeq) plans.value = []
        }
      },
    )

    // 选中维护计划后，截止日期自动取计划的下次到期日
    watch(
      () => createForm.plan_id,
      (planId) => {
        if (!planId) return
        const plan = plans.value.find((p) => p.id === planId)
        if (plan?.next_due_date) createForm.due_date = plan.next_due_date
      },
    )

    const openCreate = () => {
      planLoadSeq += 1
      plans.value = []
      Object.assign(createForm, {
        device_id: null,
        plan_id: null,
        template_id: null,
        title: '',
        assignee: '',
        due_date: '',
        priority: 'normal',
        remark: '',
      })
      createVisible.value = true
    }

    const submitCreate = async () => {
      if (!createForm.device_id) {
        ElMessage.warning('请选择设备')
        return
      }
      creating.value = true
      try {
        await createWorkOrder({
          device_id: createForm.device_id,
          plan_id: createForm.plan_id || null,
          template_id: createForm.template_id || null,
          title: createForm.title || null,
          assignee: createForm.assignee || null,
          due_date: createForm.due_date || null,
          priority: createForm.priority,
          remark: createForm.remark || null,
        })
        ElMessage.success('工单已创建')
        createVisible.value = false
        await load()
      } catch (e) {
        ElMessage.error(e.response?.data?.detail || '创建失败')
      } finally {
        creating.value = false
      }
    }

    const openDetail = async (row) => {
      try {
        current.value = await getWorkOrder(row.id)
        execItems.value = (current.value.items || []).map((i) => ({ ...i }))
        detailVisible.value = true
      } catch {
        ElMessage.error('加载工单详情失败')
      }
    }

    const refreshCurrent = async () => {
      current.value = await getWorkOrder(current.value.id)
      execItems.value = (current.value.items || []).map((i) => ({ ...i }))
      await load()
    }

    const doStart = async () => {
      acting.value = true
      try {
        await startWorkOrder(current.value.id)
        ElMessage.success('工单已开始')
        await refreshCurrent()
      } catch (e) {
        ElMessage.error(e.response?.data?.detail || '操作失败')
      } finally {
        acting.value = false
      }
    }

    const doSave = async () => {
      const failNoRemark = execItems.value.find((i) => i.result === 'fail' && !i.remark)
      if (failNoRemark) {
        ElMessage.warning(`第 ${failNoRemark.seq} 项不合格，请填写备注`)
        return
      }
      acting.value = true
      try {
        await executeWorkOrder(current.value.id, {
          items: execItems.value.map((i) => ({
            id: i.id,
            result: i.result,
            remark: i.remark || null,
          })),
        })
        ElMessage.success('执行结果已保存')
        await refreshCurrent()
      } catch (e) {
        ElMessage.error(e.response?.data?.detail || '保存失败')
      } finally {
        acting.value = false
      }
    }

    const doSubmit = async () => {
      acting.value = true
      try {
        await submitWorkOrder(current.value.id)
        ElMessage.success('已提交验收')
        await refreshCurrent()
      } catch (e) {
        ElMessage.error(e.response?.data?.detail || '提交失败')
      } finally {
        acting.value = false
      }
    }

    const doAccept = async () => {
      acting.value = true
      try {
        await acceptWorkOrder(current.value.id)
        ElMessage.success('工单已验收完成')
        await refreshCurrent()
      } catch (e) {
        ElMessage.error(e.response?.data?.detail || '验收失败')
      } finally {
        acting.value = false
      }
    }

    const doCancel = async () => {
      try {
        const { value } = await ElMessageBox.prompt('请填写取消原因', '取消工单', {
          confirmButtonText: '确认取消',
          cancelButtonText: '返回',
          inputPlaceholder: '取消原因',
        })
        await cancelWorkOrder(current.value.id, value || '')
        ElMessage.success('工单已取消')
        await refreshCurrent()
      } catch { /* cancelled */ }
    }

    onMounted(() => {
      if (route.query.status) statusFilter.value = String(route.query.status)
      load()
      loadStats()
      loadOptions()
    })

    return {
      orders, devices, templates, plans, loading, statusFilter, onlyOpen, overdueOnly, counts,
      filterByStatus, filterOverdue,
      createVisible, creating, createForm,
      detailVisible, current, execItems, acting, editable,
      statusLabel, statusType, maintenanceTypeLabel,
      load, openCreate, submitCreate, openDetail,
      doStart, doSave, doSubmit, doAccept, doCancel,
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
/* 统计卡可点击筛选 */
.stat-card--click {
  text-align: left;
  font: inherit;
  cursor: pointer;
  transition: border-color 0.14s ease, box-shadow 0.14s ease;
}
.stat-card--click:hover {
  border-color: #BFD3FF;
  box-shadow: 0 2px 6px rgba(16, 24, 40, 0.05);
}
.stat-card--click:active { transform: translateY(0.5px); }
.stat-value { font-size: 24px; font-weight: 700; color: #101828; }
.stat-value.warning { color: #B54708; }
.stat-value.danger { color: #B42318; }
.stat-label { font-size: 12px; color: #667085; }

.filter-bar {
  display: flex;
  align-items: center;
  margin-bottom: 12px;
}
.filter-bar-left { display: flex; align-items: center; gap: 14px; }

.row-id { color: #667085; }
.row-meta { color: #98A2B3; }
.plan-link { color: #175CD3; }
.order-head-item .plan-link { color: #175CD3; }
.form-hint { margin-top: 4px; font-size: 12px; color: #667085; }
.text-danger { color: #B42318; font-weight: 600; }
.text-success { color: #067647; font-weight: 600; }

.order-head {
  display: flex;
  gap: 28px;
  padding: 12px 14px;
  background: #F9FAFB;
  border: 1px solid #EAECF0;
  border-radius: 8px;
  margin-bottom: 12px;
  font-size: 13px;
}
.order-head-item { display: flex; align-items: center; gap: 6px; }
.order-head-item .label { color: #667085; }

.exec-table { margin-bottom: 8px; }
.order-remark { font-size: 13px; color: #475467; }

@media (max-width: 900px) {
  .stat-grid { grid-template-columns: repeat(2, 1fr); }
  .order-head { flex-wrap: wrap; gap: 12px; }
}
</style>
