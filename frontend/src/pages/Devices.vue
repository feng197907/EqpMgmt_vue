<template>
  <div class="devices-page">
    <!-- 页面头 -->
    <div class="page-header">
      <div class="page-header-left">
        <h1 class="page-title">设备管理</h1>
        <p class="page-subtitle">共 <strong>{{ devices.length }}</strong> 台设备</p>
      </div>
      <div class="page-header-right">
        <el-button type="primary" @click="openCreate">
          <el-icon style="margin-right:4px;"><Plus /></el-icon>新增设备
        </el-button>
      </div>
    </div>

    <!-- 筛选栏 -->
    <div class="filter-bar">
      <div class="filter-bar-left">
        <el-input
          v-model="filters.keyword"
          class="filter-search"
          placeholder="搜索设备编码或名称"
          clearable
          :prefix-icon="Search"
          @keyup.enter="load"
          @clear="load"
        />
        <el-checkbox
          v-model="filters.showInactive"
          class="filter-check"
          @change="load"
        >
          包含已停用设备
        </el-checkbox>
      </div>
      <div class="filter-bar-right">
        <el-button @click="load" :loading="loading">
          <el-icon><Refresh /></el-icon>
        </el-button>
      </div>
    </div>

    <!-- 设备表格 -->
    <el-card class="table-card" :body-style="{ padding: 0 }">
      <el-table
        :data="devices"
        v-loading="loading"
        row-class-name="table-row"
        style="width: 100%;"
        header-cell-class-name="table-header-cell"
      >
        <el-table-column prop="id" label="ID" width="72" align="center">
          <template #default="{ row }">
            <span class="row-id">#{{ row.id }}</span>
          </template>
        </el-table-column>

        <el-table-column prop="device_code" label="设备编码" width="160">
          <template #default="{ row }">
            <span class="device-code">{{ row.device_code }}</span>
          </template>
        </el-table-column>

        <el-table-column prop="device_name" label="设备名称" min-width="200">
          <template #default="{ row }">
            <span class="device-name">{{ row.device_name }}</span>
          </template>
        </el-table-column>

        <el-table-column prop="model" label="型号/规格" width="150">
          <template #default="{ row }">
            <span class="row-meta">{{ row.model || '—' }}</span>
          </template>
        </el-table-column>

        <el-table-column prop="location" label="存放位置" width="160">
          <template #default="{ row }">
            <span class="row-meta">{{ row.location || '—' }}</span>
          </template>
        </el-table-column>

        <el-table-column prop="status" label="状态" width="110" align="center">
          <template #default="{ row }">
            <el-tag :type="statusTagType(row.status)" size="small">{{ statusLabel(row.status) }}</el-tag>
          </template>
        </el-table-column>

        <el-table-column label="操作" width="260" fixed="right" align="center">
          <template #default="{ row }">
            <div class="action-btn-group">
              <el-button size="small" @click="openEdit(row)" style="padding:4px 8px;">
                <el-icon style="margin-right:3px;"><Edit /></el-icon>编辑
              </el-button>
              <el-button size="small" type="warning" plain @click="openChange(row)" style="padding:4px 8px;">
                状态变更
              </el-button>
              <el-button size="small" type="danger" plain @click="del(row.id)" style="padding:4px 8px;">
                <el-icon style="margin-right:3px;"><Delete /></el-icon>删除
              </el-button>
            </div>
          </template>
        </el-table-column>
        <template #empty>
          <div class="table-empty">
            <div class="table-empty__icon">
              <el-icon><Monitor /></el-icon>
            </div>
            <p class="table-empty__title">还没有录入任何设备</p>
            <p class="table-empty__desc">新增第一台设备后，这里会显示台账、状态与校准到期信息</p>
            <el-button type="primary" @click="openCreate">新增设备</el-button>
          </div>
        </template>
      </el-table>
    </el-card>

    <!-- 新增/编辑弹窗 -->
    <el-dialog
      v-model="dialogVisible"
      :title="isEdit ? '编辑设备' : '新增设备'"
      width="480px"
      :close-on-click-modal="false"
      align-center
    >
      <el-form ref="formRef" :model="form" :rules="rules" label-position="top" class="form-vertical">
        <el-row :gutter="16">
          <el-col :span="24">
            <el-form-item label="设备编码" prop="device_code">
              <el-input v-model="form.device_code" placeholder="请输入唯一编码" :disabled="isEdit" />
            </el-form-item>
          </el-col>
          <el-col :span="24">
            <el-form-item label="设备名称" prop="device_name">
              <el-input v-model="form.device_name" placeholder="请输入设备名称" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="型号/规格">
              <el-input v-model="form.model" placeholder="型号规格" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="存放位置">
              <el-input v-model="form.location" placeholder="存放位置" />
            </el-form-item>
          </el-col>
          <el-col :span="24" v-if="isEdit">
            <el-form-item label="运行状态">
              <el-select v-model="form.status" style="width:100%;">
                <el-option v-for="s in statusOptions" :key="s.value" :label="s.label" :value="s.value" />
              </el-select>
              <div style="color:#909399;font-size:12px;width:100%;">
                停用/报废等关键状态请通过「状态变更」走审批流程。
              </div>
            </el-form-item>
          </el-col>
        </el-row>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible = false">取消</el-button>
        <el-button type="primary" :loading="saving" @click="submit">
          {{ saving ? '保存中...' : '保 存' }}
        </el-button>
      </template>
    </el-dialog>

    <!-- 状态变更申请 -->
    <el-dialog v-model="changeDialogVisible" title="设备状态变更申请" width="480px">
      <p style="margin-top:0;color:#606266;">
        设备：<strong>{{ changeDevice?.device_code }}</strong> {{ changeDevice?.device_name }}
      </p>
      <el-form label-width="90px">
        <el-form-item label="当前状态">
          <el-tag size="small">{{ statusLabel(changeDevice?.status) }}</el-tag>
        </el-form-item>
        <el-form-item label="目标状态">
          <el-select v-model="changeForm.new_status" style="width:100%;">
            <el-option v-for="s in statusOptions" :key="s.value" :label="s.label" :value="s.value" />
          </el-select>
        </el-form-item>
        <el-form-item label="变更原因">
          <el-input v-model="changeForm.reason" type="textarea" :rows="3" placeholder="请说明变更原因" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="changeDialogVisible = false">取消</el-button>
        <el-button type="primary" :loading="changeSaving" @click="submitChange">提交申请</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script>
import { ref, reactive, onMounted } from 'vue'
import { Plus, Search, Refresh, Edit, Delete, Monitor } from '@element-plus/icons-vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { listDevices, createDevice, updateDevice, deleteDevice } from '../api/devices'
import { createDeviceChange } from '../api/device_changes'

export default {
  name: 'DevicesPage',
  components: { Plus, Search, Refresh, Edit, Delete, Monitor },
  setup() {
    const devices = ref([])
    const loading = ref(false)
    const saving = ref(false)
    const dialogVisible = ref(false)
    const isEdit = ref(false)
    const editId = ref(null)
    const formRef = ref(null)

    const filters = reactive({ keyword: '', showInactive: false })

    // 与 GitHub 版一致的 7 种设备状态
    const statusOptions = [
      { value: 'active', label: '运行中' },
      { value: 'maintenance', label: '维护中' },
      { value: 'inactive', label: '停用' },
      { value: 'retired', label: '报废' },
      { value: 'debug', label: '调试' },
      { value: 'standby', label: '待机' },
      { value: 'repair', label: '维修' },
    ]
    const statusLabels = {
      active: '运行中', maintenance: '维护中', inactive: '停用', retired: '报废',
      debug: '调试', standby: '待机', repair: '维修',
    }
    const statusLabel = (s) => statusLabels[s] || s || '—'
    const statusTagType = (s) => ({
      active: 'success', maintenance: 'warning', repair: 'danger',
      inactive: 'info', retired: 'info', debug: 'primary', standby: 'info',
    }[s] || 'info')

    const changeDialogVisible = ref(false)
    const changeSaving = ref(false)
    const changeDevice = ref(null)
    const changeForm = reactive({ new_status: '', reason: '' })

    const form = reactive({
      device_code: '',
      device_name: '',
      model: '',
      location: '',
      status: 'active',
    })

    const rules = {
      device_code: [{ required: true, message: '请输入设备编码', trigger: 'blur' }],
      device_name: [{ required: true, message: '请输入设备名称', trigger: 'blur' }],
    }

    const resetForm = () => {
      form.device_code = ''
      form.device_name = ''
      form.model = ''
      form.location = ''
      form.status = 'active'
      editId.value = null
      isEdit.value = false
    }

    const load = async () => {
      loading.value = true
      try {
        const params = { show_inactive: filters.showInactive }
        let data = await listDevices(params)
        if (filters.keyword) {
          const kw = filters.keyword.toLowerCase()
          data = data.filter(d =>
            (d.device_code?.toLowerCase().includes(kw)) ||
            (d.device_name?.toLowerCase().includes(kw))
          )
        }
        devices.value = data
      } catch (e) {
        ElMessage.error('加载设备列表失败')
      } finally {
        loading.value = false
      }
    }

    const openCreate = () => {
      resetForm()
      dialogVisible.value = true
    }

    const openEdit = (row) => {
      isEdit.value = true
      editId.value = row.id
      form.device_code = row.device_code
      form.device_name = row.device_name
      form.model = row.model || ''
      form.location = row.location || ''
      form.status = row.status || 'active'
      dialogVisible.value = true
    }

    const submit = async () => {
      const valid = await formRef.value.validate().catch(() => false)
      if (!valid) return
      saving.value = true
      try {
        const payload = {
          device_code: form.device_code,
          device_name: form.device_name,
          model: form.model || null,
          location: form.location || null,
        }
        if (isEdit.value) {
          payload.status = form.status
          await updateDevice(editId.value, payload)
          ElMessage.success('设备信息已更新')
        } else {
          await createDevice(payload)
          ElMessage.success('设备创建成功')
        }
        dialogVisible.value = false
        await load()
      } catch (e) {
        ElMessage.error(e.response?.data?.detail || '操作失败，请重试')
      } finally {
        saving.value = false
      }
    }

    const openChange = (row) => {
      changeDevice.value = row
      changeForm.new_status = row.status === 'active' ? 'inactive' : 'active'
      changeForm.reason = ''
      changeDialogVisible.value = true
    }

    const submitChange = async () => {
      if (!changeForm.new_status) {
        ElMessage.warning('请选择目标状态')
        return
      }
      changeSaving.value = true
      try {
        await createDeviceChange({
          device_id: changeDevice.value.id,
          new_status: changeForm.new_status,
          reason: changeForm.reason,
        })
        ElMessage.success('状态变更申请已提交，等待审批')
        changeDialogVisible.value = false
        await load()
      } catch (e) {
        ElMessage.error(e.response?.data?.detail || '提交失败')
      } finally {
        changeSaving.value = false
      }
    }

    const del = async (id) => {
      try {
        await ElMessageBox.confirm('确认要删除该设备吗？此操作不可恢复。', '删除确认', {
          type: 'warning',
          confirmButtonText: '确认删除',
          cancelButtonText: '取消',
          confirmButtonClass: 'el-button--danger',
        })
        await deleteDevice(id)
        ElMessage.success('删除成功')
        await load()
      } catch (e) { /* cancelled */ }
    }

    onMounted(load)

    return {
      devices, loading, saving, filters,
      dialogVisible, isEdit, editId, formRef, form, rules,
      statusOptions, statusLabel, statusTagType,
      changeDialogVisible, changeSaving, changeDevice, changeForm,
      Search,
      load, openCreate, openEdit, submit, del, openChange, submitChange,
    }
  },
}
</script>

<style scoped>
.devices-page {}

/* 筛选栏 */

.filter-bar-left {
  display: flex;
  align-items: center;
  gap: 12px;
  flex-wrap: wrap;
}

.filter-bar-right {
  display: flex;
  align-items: center;
  gap: 8px;
}

/* 表格卡片 */
.table-card {}

.row-id {
  font-size: 12px;
  color: var(--el-text-color-secondary);
  font-variant-numeric: tabular-nums;
}

.device-code {
  font-family: 'Courier New', monospace;
  font-size: 12.5px;
  color: var(--el-color-primary);
  background: var(--el-color-primary-light-9);
  padding: 2px 7px;
  border-radius: 4px;
  font-weight: 600;
}

.device-name {
  font-size: 14px;
  font-weight: 500;
  color: var(--el-text-color-primary);
}

.row-meta {
  font-size: 13px;
  color: var(--el-text-color-secondary);
}

:deep(.table-header-cell) {
  background: #f8fafc !important;
  font-size: 11.5px !important;
  font-weight: 600 !important;
  text-transform: uppercase;
  letter-spacing: 0.5px;
  color: var(--el-text-color-secondary) !important;
  border-bottom: 2px solid var(--el-border-color) !important;
}

:deep(.table-row) {
  transition: background 0.1s;
}

:deep(.table-row:hover > td) {
  background: #f0f7ff !important;
}

/* 表单垂直布局 */
.form-vertical :deep(.el-form-item__label) {
  font-weight: 600;
  font-size: 13px;
  color: var(--el-text-color-regular);
  padding-bottom: 4px;
}
</style>
