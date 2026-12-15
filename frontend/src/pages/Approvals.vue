<template>
  <div>
    <h2 style="margin:0 0 16px;">审批任务</h2>

    <el-tabs v-model="activeTab" style="margin-bottom:16px;">
      <el-tab-pane label="文档审批" name="documents" />
      <el-tab-pane label="设备状态变更" name="changes" />
    </el-tabs>

    <!-- 文档审批 -->
    <el-card v-if="activeTab === 'documents'">
      <el-table :data="requests" stripe v-loading="loading" empty-text="暂无待审批任务">
        <el-table-column prop="id" label="ID" width="80" />
        <el-table-column prop="doc_id" label="文档ID" width="80" />
        <el-table-column prop="doc_name" label="文档名称" min-width="200" />
        <el-table-column prop="created_by" label="提交者" width="120" />
        <el-table-column prop="status" label="状态" width="100">
          <template #default="{ row }">
            <el-tag :type="row.status === 'pending' ? 'warning' : 'info'" size="small">
              {{ statusLabel(row.status) }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="180">
          <template #default="{ row }">
            <el-button size="small" type="success" @click="approve(row.id)">
              通过
            </el-button>
            <el-button size="small" type="danger" @click="reject(row.id)">
              拒绝
            </el-button>
          </template>
        </el-table-column>
      </el-table>
    </el-card>

    <!-- 设备状态变更审批 -->
    <el-card v-else>
      <div class="change-toolbar">
        <el-input
          v-model="changeFilter.keyword"
          placeholder="搜索设备名称 / 编码 / 申请人 / 原因"
          clearable
          style="width: 280px;"
        />
        <el-select v-model="changeFilter.status" placeholder="状态" style="width: 130px;">
          <el-option label="待处理" value="pending" />
          <el-option label="已批准" value="approved" />
          <el-option label="已驳回" value="rejected" />
          <el-option label="全部状态" value="" />
        </el-select>
        <el-button @click="resetChangeFilter">重置</el-button>
        <div class="change-toolbar__spacer" />
        <el-button
          type="primary"
          :disabled="!selectedPendingChanges.length"
          :loading="batchLoading"
          @click="batchDecide('approve')"
        >
          批量批准（{{ selectedPendingChanges.length }}）
        </el-button>
        <el-button
          type="danger"
          plain
          :disabled="!selectedPendingChanges.length"
          :loading="batchLoading"
          @click="batchDecide('reject')"
        >
          批量驳回
        </el-button>
      </div>

      <el-table
        ref="changeTableRef"
        :data="filteredChanges"
        stripe
        v-loading="changesLoading"
        empty-text="暂无符合条件的变更申请"
        @selection-change="onChangeSelection"
      >
        <el-table-column type="selection" width="46" :selectable="(row) => row.status === 'pending'" />
        <el-table-column prop="id" label="ID" width="70" />
        <el-table-column label="设备" min-width="220">
          <template #default="{ row }">
            <div style="line-height:1.4;">{{ row.device_name || '—' }}</div>
            <div style="color:#909399;font-size:12px;line-height:1.4;">
              {{ row.device_code || '—' }}
              <span v-if="row.device_id">· ID {{ row.device_id }}</span>
            </div>
          </template>
        </el-table-column>
        <el-table-column prop="new_status" label="目标状态" width="120">
          <template #default="{ row }">{{ deviceStatusLabel(row.new_status) }}</template>
        </el-table-column>
        <el-table-column prop="reason" label="变更原因" min-width="180" show-overflow-tooltip />
        <el-table-column prop="requested_by" label="申请人" width="120" />
        <el-table-column label="状态" width="100">
          <template #default="{ row }">
            <el-tag :type="changeStatusTagType(row.status)" size="small">
              {{ statusLabel(row.status) }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="200">
          <template #default="{ row }">
            <template v-if="row.status === 'pending'">
              <el-button size="small" type="success" @click="decideChange(row, 'approve')">批准</el-button>
              <el-button size="small" type="danger" @click="decideChange(row, 'reject')">驳回</el-button>
            </template>
            <span v-else style="color:#909399;font-size:12px;">已处理</span>
          </template>
        </el-table-column>
      </el-table>
    </el-card>
  </div>
</template>

<script>
import { ref, reactive, computed, onMounted, watch } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import api from '../api/auth'
import { listDeviceChanges, decideDeviceChange } from '../api/device_changes'
import {
  approvalStatusLabel as statusLabel,
  deviceStatusLabel,
} from '../utils/fieldLabels'

export default {
  setup() {
    const requests = ref([])
    const loading = ref(false)
    const activeTab = ref('documents')
    const changeRequests = ref([])
    const changesLoading = ref(false)
    const currentUsername = ref('')
    const changeTableRef = ref(null)
    const changeSelection = ref([])
    const batchLoading = ref(false)
    const changeFilter = reactive({ keyword: '', status: 'pending' })

    // 仅内置 admin 账号审批时跳过密码输入；其他账号保持原电子签名流程
    const isSignaturePasswordExempt = computed(() => currentUsername.value === 'admin')

    const selectedPendingChanges = computed(() =>
      changeSelection.value.filter((row) => row.status === 'pending')
    )

    const filteredChanges = computed(() => {
      const keyword = changeFilter.keyword.trim().toLowerCase()
      if (!keyword) return changeRequests.value
      return changeRequests.value.filter((row) => [
        row.device_name,
        row.device_code,
        row.requested_by,
        row.reason,
        deviceStatusLabel(row.new_status),
      ].some((value) => String(value || '').toLowerCase().includes(keyword)))
    })

    const changeStatusTagType = (status) => ({
      pending: 'warning', approved: 'success', rejected: 'danger',
    }[status] || 'info')

    const load = async () => {
      loading.value = true
      try {
        const res = await api.get('/api/v1/approvals/')
        requests.value = res.data
      } catch (e) {
        const detail = e?.response?.data?.detail
        ElMessage.error((typeof detail === 'object' ? detail?.message : detail) || '加载审批列表失败')
      } finally {
        loading.value = false
      }
    }

    // 提交审批决定；admin 传空密码，后端按内置账号白名单放行并仍记录签名
    const submitApproval = async (id, action, password) => {
      await api.post(`/api/v1/approvals/${id}/${action}`, { password, comment: '' })
      ElMessage.success(action === 'approve' ? '审批已通过（已签名）' : '已拒绝（已签名）')
      await load()
    }

    // 电子签名确认：admin 免输密码，其他账号必须通过密码二次验证（21 CFR Part 11）
    const signConfirm = async (id, action) => {
      const isApprove = action === 'approve'
      try {
        if (isSignaturePasswordExempt.value) {
          await submitApproval(id, action, '')
          return
        }
        const { value: password } = await ElMessageBox.prompt(
          '请输入您的登录密码以完成电子签名确认（连续 3 次错误将锁定 5 分钟）：',
          isApprove ? '电子签名 · 审批通过' : '电子签名 · 审批拒绝',
          {
            confirmButtonText: '签名并确认',
            cancelButtonText: '取消',
            inputType: 'password',
            inputPattern: /\S+/,
            inputErrorMessage: '请输入密码',
            type: isApprove ? 'success' : 'warning',
          },
        )
        await submitApproval(id, action, password)
      } catch (e) {
        if (e !== 'cancel' && e !== 'close') {
          const detail = e?.response?.data?.detail
          const msg = typeof detail === 'object' ? detail?.message : detail
          ElMessage.error(msg || '电子签名失败')
          if (detail?.locked) await load()
        }
      }
    }

    const approve = (id) => signConfirm(id, 'approve')
    const reject = (id) => signConfirm(id, 'reject')

    // 设备状态变更审批：状态筛选走后端，关键词筛选在本地结果上做
    const loadChanges = async () => {
      changesLoading.value = true
      try {
        const params = changeFilter.status ? { status: changeFilter.status } : {}
        changeRequests.value = await listDeviceChanges(params)
        changeSelection.value = []
        changeTableRef.value?.clearSelection?.()
      } catch (e) {
        ElMessage.error('加载状态变更申请失败')
      } finally {
        changesLoading.value = false
      }
    }

    const onChangeSelection = (rows) => { changeSelection.value = rows }

    const resetChangeFilter = () => {
      changeFilter.keyword = ''
      changeFilter.status = 'pending'
      loadChanges()
    }

    // 提交状态变更决定；admin 同样免输密码，后端仍记录签名
    const submitChangeDecision = async (row, action, password) => {
      await decideDeviceChange(row.id, { action, comment: '', password })
      ElMessage.success(action === 'approve' ? '已批准' : '已驳回')
      await loadChanges()
    }

    const decideChange = async (row, action) => {
      const isApprove = action === 'approve'
      try {
        if (isSignaturePasswordExempt.value) {
          await submitChangeDecision(row, action, '')
          return
        }
        const { value: password } = await ElMessageBox.prompt(
          '请输入登录密码以完成电子签名确认：',
          isApprove ? '签名 · 批准变更' : '签名 · 驳回变更',
          { confirmButtonText: '签名并确认', cancelButtonText: '取消', inputType: 'password', inputPattern: /\S+/ },
        )
        await submitChangeDecision(row, action, password)
      } catch (e) {
        if (e !== 'cancel' && e !== 'close') {
          const detail = e?.response?.data?.detail
          ElMessage.error((typeof detail === 'object' ? detail?.message : detail) || '操作失败')
        }
      }
    }

    // 批量审批：admin 直接提交，其他账号只弹一次密码后用同一密码逐条签名
    const batchDecide = async (action) => {
      const rows = selectedPendingChanges.value
      if (!rows.length) {
        ElMessage.warning('请先勾选待处理的变更申请')
        return
      }
      const verb = action === 'approve' ? '批准' : '驳回'
      let password = ''
      if (!isSignaturePasswordExempt.value) {
        try {
          const { value } = await ElMessageBox.prompt(
            `将${verb}选中的 ${rows.length} 条变更申请，请输入登录密码确认：`,
            `批量${verb}`,
            {
              confirmButtonText: `确认${verb}`,
              cancelButtonText: '取消',
              inputType: 'password',
              inputPattern: /\S+/,
              inputErrorMessage: '请输入密码',
              type: action === 'approve' ? 'success' : 'warning',
            },
          )
          password = value
        } catch (e) {
          return
        }
      }

      batchLoading.value = true
      let succeeded = 0
      try {
        for (const row of rows) {
          await decideDeviceChange(row.id, { action, comment: '', password })
          succeeded += 1
        }
        ElMessage.success(`已${verb} ${succeeded} 条变更申请`)
        await loadChanges()
      } catch (e) {
        const detail = e?.response?.data?.detail
        const reason = typeof detail === 'object' ? detail?.message : detail
        ElMessage.error(
          `${succeeded ? `已${verb} ${succeeded} 条，其余失败：` : `批量${verb}失败：`}${reason || '请稍后重试'}`
        )
        await loadChanges()
      } finally {
        batchLoading.value = false
      }
    }

    const loadCurrentUser = async () => {
      try {
        const res = await api.get('/api/v1/auth/me')
        currentUsername.value = res.data?.username || ''
      } catch (e) {
        currentUsername.value = ''
      }
    }

    watch(activeTab, (tab) => { if (tab === 'changes') loadChanges() })
    watch(() => changeFilter.status, () => {
      if (activeTab.value === 'changes') loadChanges()
    })
    watch(() => changeFilter.keyword, () => {
      changeSelection.value = []
      changeTableRef.value?.clearSelection?.()
    })
    onMounted(() => {
      load()
      loadCurrentUser()
    })

    return {
      requests, loading, approve, reject, statusLabel, deviceStatusLabel,
      activeTab, changeRequests, changesLoading, loadChanges, decideChange,
      currentUsername, isSignaturePasswordExempt,
      changeTableRef, changeFilter, filteredChanges, changeSelection,
      selectedPendingChanges, batchLoading, onChangeSelection, resetChangeFilter,
      changeStatusTagType, batchDecide,
    }
  },
}
</script>

<style scoped>
.change-toolbar {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 8px;
  margin-bottom: 14px;
}

.change-toolbar__spacer {
  flex: 1;
}
</style>
