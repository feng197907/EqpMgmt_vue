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
      <el-table :data="changeRequests" stripe v-loading="changesLoading" empty-text="暂无待处理的状态变更">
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
        <el-table-column label="操作" width="200">
          <template #default="{ row }">
            <el-button size="small" type="success" @click="decideChange(row, 'approve')">批准</el-button>
            <el-button size="small" type="danger" @click="decideChange(row, 'reject')">驳回</el-button>
          </template>
        </el-table-column>
      </el-table>
    </el-card>
  </div>
</template>

<script>
import { ref, computed, onMounted, watch } from 'vue'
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

    // 仅内置 admin 账号审批时跳过密码输入；其他账号保持原电子签名流程
    const isSignaturePasswordExempt = computed(() => currentUsername.value === 'admin')

    const load = async () => {
      loading.value = true
      try {
        const res = await api.get('/api/v1/approvals/')
        requests.value = res.data
      } catch (e) {
        ElMessage.error('加载审批列表失败')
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

    // 设备状态变更审批
    const loadChanges = async () => {
      changesLoading.value = true
      try {
        changeRequests.value = await listDeviceChanges({ status: 'pending' })
      } catch (e) {
        ElMessage.error('加载状态变更申请失败')
      } finally {
        changesLoading.value = false
      }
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

    const loadCurrentUser = async () => {
      try {
        const res = await api.get('/api/v1/auth/me')
        currentUsername.value = res.data?.username || ''
      } catch (e) {
        currentUsername.value = ''
      }
    }

    watch(activeTab, (tab) => { if (tab === 'changes') loadChanges() })
    onMounted(() => {
      load()
      loadCurrentUser()
    })

    return {
      requests, loading, approve, reject, statusLabel, deviceStatusLabel,
      activeTab, changeRequests, changesLoading, loadChanges, decideChange,
      currentUsername, isSignaturePasswordExempt,
    }
  },
}
</script>
