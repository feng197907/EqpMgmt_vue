<template>
  <div class="devices-page">
    <!-- 页面头 -->
    <div class="page-header">
      <div class="page-header-left">
        <h1 class="page-title">设备管理</h1>
        <p class="page-subtitle">共 <strong>{{ total }}</strong> 台设备</p>
      </div>
      <div class="page-header-right">
        <el-button @click="openImport">
          <el-icon style="margin-right:4px;"><Upload /></el-icon>批量导入
        </el-button>
        <el-button @click="openLabelPrint">
          <el-icon style="margin-right:4px;"><Grid /></el-icon>批量打印贴标
        </el-button>
        <el-button :loading="exporting" @click="doExport">
          导出 Excel
        </el-button>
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
          @keyup.enter="search"
          @clear="search"
        />
        <el-checkbox
          v-model="filters.showInactive"
          class="filter-check"
          @change="search"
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
        ref="tableRef"
        :data="devices"
        v-loading="loading"
        row-class-name="table-row"
        style="width: 100%;"
        header-cell-class-name="table-header-cell"
        @selection-change="onSelectionChange"
      >
        <el-table-column type="selection" width="46" align="center" />
        <el-table-column prop="id" label="ID" width="72" align="center">
          <template #default="{ row }">
            <span class="row-id">#{{ row.id }}</span>
          </template>
        </el-table-column>

        <el-table-column prop="device_code" label="设备编码" width="160">
          <template #default="{ row }">
            <span class="device-code device-code--link" :title="'查看设备详情与文档'" @click="openDetail(row)">
              {{ row.device_code }}
            </span>
          </template>
        </el-table-column>

        <el-table-column prop="device_name" label="设备名称" min-width="200">
          <template #default="{ row }">
            <span class="device-name device-name--link" :title="'查看设备详情与文档'" @click="openDetail(row)">
              {{ row.device_name }}
            </span>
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

      <!-- 分页（P2-1） -->
      <div v-if="total > pageSize" class="pagination-bar">
        <el-pagination
          v-model:current-page="page"
          v-model:page-size="pageSize"
          :total="total"
          :page-sizes="[20, 50, 100]"
          layout="total, sizes, prev, pager, next, jumper"
          background
          @current-change="load"
          @size-change="onSizeChange"
        />
      </div>
    </el-card>

    <!-- 新增/编辑弹窗 -->
    <el-dialog
      class="device-dialog"
      v-model="dialogVisible"
      :title="isEdit ? '编辑设备' : '新增设备'"
      width="760px"
      :close-on-click-modal="false"
      align-center
    >
      <el-form ref="formRef" :model="form" :rules="rules" label-position="top" class="form-vertical">
        <el-row :gutter="16">
          <el-col :span="24">
            <el-form-item prop="device_code">
              <template #label>
                <div class="code-label-row">
                  <span>设备编码</span>
                  <el-button link type="primary" size="small" class="scan-trigger" @click="scanVisible = true">
                    <svg class="scan-trigger-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
                      <path d="M3 8V5a2 2 0 0 1 2-2h3" />
                      <path d="M16 3h3a2 2 0 0 1 2 2v3" />
                      <path d="M21 16v3a2 2 0 0 1-2 2h-3" />
                      <path d="M8 21H5a2 2 0 0 1-2-2v-3" />
                      <path d="M7 12h10" />
                    </svg>摄像头扫码
                  </el-button>
                </div>
              </template>
              <el-input
                v-model="form.device_code"
                placeholder="扫码枪扫描，或输入唯一编码"
                :disabled="isEdit"
                @input="onScanInput"
                @keydown.enter="onScanGunKey"
              />
              <div class="scan-hint">
                支持扫码枪直接扫描，也可用摄像头识别二维码/条码。二维码内容推荐：
                <code>CODE=编码;NAME=名称;MODEL=型号;LOC=位置</code>
              </div>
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

          <el-col :span="24">
            <el-divider content-position="left" class="form-divider">设备档案（选填，用于审计追溯）</el-divider>
          </el-col>
          <el-col :span="12">
            <el-form-item label="出厂序列号">
              <el-input v-model="form.serial_no" placeholder="序列号 / SN" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="制造商">
              <el-input v-model="form.manufacturer" placeholder="生产厂家" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="供应商">
              <el-input v-model="form.supplier" placeholder="供应商" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="固定资产编号">
              <el-input v-model="form.asset_no" placeholder="资产卡片编号" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="使用部门">
              <el-input v-model="form.department" placeholder="使用部门" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="产线 / 车间">
              <el-input v-model="form.production_line" placeholder="所在产线或车间" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="关键性分级">
              <el-select v-model="form.criticality" clearable placeholder="请选择" style="width:100%;">
                <el-option label="A 类（关键）" value="A" />
                <el-option label="B 类（重要）" value="B" />
                <el-option label="C 类（一般）" value="C" />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="验证状态">
              <el-select v-model="form.validation_status" clearable placeholder="请选择" style="width:100%;">
                <el-option label="未验证" value="未验证" />
                <el-option label="IQ 已完成" value="IQ" />
                <el-option label="OQ 已完成" value="OQ" />
                <el-option label="PQ 已完成" value="PQ" />
                <el-option label="已验证" value="已验证" />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="投运日期">
              <el-date-picker
                v-model="form.commission_date"
                type="date"
                value-format="YYYY-MM-DD"
                placeholder="选择日期"
                style="width:100%;"
              />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="保修到期">
              <el-date-picker
                v-model="form.warranty_until"
                type="date"
                value-format="YYYY-MM-DD"
                placeholder="选择日期"
                style="width:100%;"
              />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="设备责任人">
              <el-input v-model="form.owner" placeholder="设备责任人" />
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

    <!-- 批量导入设备 -->
    <el-dialog
      v-model="importVisible"
      title="批量导入设备"
      width="600px"
      :close-on-click-modal="false"
      class="import-dialog"
    >
      <div class="import-body">
        <div class="import-tip">
          请先下载模板，按表头填写后上传。设备编码为必填项，同编码设备按下方规则处理。
        </div>
        <div class="import-row">
          <span class="import-label">同编码处理</span>
          <el-radio-group v-model="importMode">
            <el-radio value="upsert">更新已有设备</el-radio>
            <el-radio value="skip">跳过已有设备</el-radio>
          </el-radio-group>
        </div>
        <div class="import-row">
          <span class="import-label">选择文件</span>
          <el-upload
            ref="uploadRef"
            :auto-upload="false"
            :limit="1"
            accept=".xlsx"
            :on-change="onImportFileChange"
            :on-exceed="onImportExceed"
          >
            <el-button>选择 Excel 文件</el-button>
            <template #tip>
              <div class="el-upload__tip">仅支持 .xlsx，单次建议不超过 1000 行</div>
            </template>
          </el-upload>
        </div>

        <div v-if="importResult" class="import-result" :class="{ 'has-error': importResult.total_errors > 0 }">
          <div class="import-result-title">导入完成</div>
          <div class="import-result-stats">
            <span>新增 <strong>{{ importResult.created }}</strong></span>
            <span>更新 <strong>{{ importResult.updated }}</strong></span>
            <span>跳过 <strong>{{ importResult.skipped }}</strong></span>
            <span :class="{ danger: importResult.total_errors > 0 }">
              失败 <strong>{{ importResult.total_errors }}</strong>
            </span>
          </div>
          <div v-if="importResult.errors?.length" class="import-errors">
            <div v-for="err in importResult.errors.slice(0, 20)" :key="err.row" class="import-error-line">
              第 {{ err.row }} 行：{{ err.message }}
            </div>
            <div v-if="importResult.total_errors > 20" class="import-error-more">
              仅显示前 20 条，其余请检查原始文件
            </div>
          </div>
        </div>
      </div>
      <template #footer>
        <el-button @click="downloadTemplate">下载模板</el-button>
        <el-button @click="importVisible = false">关闭</el-button>
        <el-button type="primary" :loading="importing" :disabled="!importFile" @click="doImport">
          开始导入
        </el-button>
      </template>
    </el-dialog>

    <!-- 批量打印设备标签（P2-3） -->
    <el-dialog
      v-model="labelVisible"
      title="批量打印设备标签"
      width="640px"
      :close-on-click-modal="false"
      class="label-dialog"
    >
      <div class="label-preview">
        <div class="label-preview__head">
          <span>本次将生成 <strong>{{ labelTargets.length }}</strong> 张标签</span>
          <span v-if="labelTooMany" class="label-warn">单次最多 120 张，请减少选择</span>
        </div>
        <div class="label-list">
          <span v-for="d in labelTargets.slice(0, 40)" :key="d.id" class="label-chip">
            {{ d.device_code }}
          </span>
          <span v-if="labelTargets.length > 40" class="label-chip label-chip--more">
            等 {{ labelTargets.length }} 台
          </span>
          <span v-if="!labelTargets.length" class="label-chip label-chip--more">
            当前无设备可打印
          </span>
        </div>
      </div>

      <el-form label-width="96px" style="margin-top:16px;">
        <el-form-item label="打印范围">
          <el-radio-group v-model="labelScope">
            <el-radio value="selected" :disabled="!selectedDevices.length">
              已选 {{ selectedDevices.length }} 台
            </el-radio>
            <el-radio value="page">当前页 {{ devices.length }} 台</el-radio>
          </el-radio-group>
        </el-form-item>
        <el-form-item label="每行张数">
          <el-radio-group v-model="labelColumns">
            <el-radio :value="2">2 列</el-radio>
            <el-radio :value="3">3 列</el-radio>
            <el-radio :value="4">4 列</el-radio>
          </el-radio-group>
        </el-form-item>
      </el-form>

      <p class="label-hint">
        标签含设备二维码（现含编码、名称、状态、型号、位置等 11 项台账信息；扫码录入仍识别编码、名称、型号、位置），
        可用系统内扫码功能直接定位设备。内容变长后码点更密，现场扫码建议选 2～3 列，4 列需保证打印清晰。
        点击「打印」会打开 A4 排版预览页，在浏览器打印对话框中即可打印或另存为 PDF。
      </p>

      <template #footer>
        <el-button @click="labelVisible = false">取消</el-button>
        <el-button
          type="primary"
          :loading="labelPrinting"
          :disabled="labelTooMany || !labelTargets.length"
          @click="doPrintLabels"
        >
          打印
        </el-button>
      </template>
    </el-dialog>

    <!-- 摄像头扫码（二维码 / 一维码） -->
    <BarcodeScanner v-model="scanVisible" @decode="applyScanned" />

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
import { computed, ref, reactive, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { Plus, Search, Refresh, Edit, Delete, Monitor, Upload, Grid } from '@element-plus/icons-vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import {
  listDevices,
  exportDevices,
  createDevice,
  updateDevice,
  deleteDevice,
  downloadDeviceImportTemplate,
  importDevices,
} from '../api/devices'
import { createDeviceChange } from '../api/device_changes'
import BarcodeScanner from '../components/BarcodeScanner.vue'
import { buildDeviceQrPayload, makeQrDataUrl, printDeviceLabels } from '../utils/deviceQr'
import { parseDeviceBarcode } from '../utils/barcode'

export default {
  name: 'DevicesPage',
  components: { Plus, Search, Refresh, Edit, Delete, Monitor, Upload, BarcodeScanner, Grid },
  setup() {
    const router = useRouter()
    const devices = ref([])
    const loading = ref(false)
    const saving = ref(false)
    const dialogVisible = ref(false)
    const scanVisible = ref(false)
    const isEdit = ref(false)
    const editId = ref(null)
    const formRef = ref(null)
    // 分页（P2-1）
    const page = ref(1)
    const pageSize = ref(20)
    const total = ref(0)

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
      serial_no: '',
      manufacturer: '',
      supplier: '',
      asset_no: '',
      department: '',
      production_line: '',
      criticality: '',
      commission_date: '',
      warranty_until: '',
      owner: '',
      validation_status: '',
    })

    const rules = {
      device_code: [{ required: true, message: '请输入设备编码', trigger: 'blur' }],
      device_name: [{ required: true, message: '请输入设备名称', trigger: 'blur' }],
    }

    const resetForm = () => {
      Object.assign(form, {
        device_code: '',
        device_name: '',
        model: '',
        location: '',
        status: 'active',
        serial_no: '',
        manufacturer: '',
        supplier: '',
        asset_no: '',
        department: '',
        production_line: '',
        criticality: '',
        commission_date: '',
        warranty_until: '',
        owner: '',
        validation_status: '',
      })
      editId.value = null
      isEdit.value = false
    }

    const load = async () => {
      loading.value = true
      try {
        const params = {
          show_inactive: filters.showInactive,
          page: page.value,
          page_size: pageSize.value,
        }
        if (filters.keyword) params.keyword = filters.keyword
        const data = await listDevices(params)
        // 分页请求返回 { items, total }，服务端已完成关键字过滤
        devices.value = Array.isArray(data) ? data : (data.items || [])
        total.value = Array.isArray(data) ? data.length : (data.total || 0)
        // 删除最后一页最后一条后回退一页
        if (!devices.value.length && page.value > 1) {
          page.value -= 1
          await load()
        }
      } catch (e) {
        ElMessage.error('加载设备列表失败')
      } finally {
        loading.value = false
      }
    }

    // ── 导出 Excel（P2-6） ──────────────────────────────────
    const exporting = ref(false)
    const doExport = async () => {
      exporting.value = true
      try {
        const params = { show_inactive: filters.showInactive }
        if (filters.keyword) params.keyword = filters.keyword
        await exportDevices(params)
        ElMessage.success('导出成功')
      } catch (e) {
        ElMessage.error('导出失败，请稍后重试')
      } finally {
        exporting.value = false
      }
    }

    // ── 批量打印贴标（P2-3） ────────────────────────────────
    const tableRef = ref(null)
    const selectedDevices = ref([])
    const labelVisible = ref(false)
    const labelScope = ref('page')
    const labelColumns = ref(3)
    const labelPrinting = ref(false)
    const onSelectionChange = (rows) => {
      selectedDevices.value = rows
    }
    const labelTargets = computed(() =>
      labelScope.value === 'selected' ? selectedDevices.value : devices.value
    )
    const labelTooMany = computed(() => labelTargets.value.length > 120)
    const openLabelPrint = () => {
      labelScope.value = selectedDevices.value.length ? 'selected' : 'page'
      labelVisible.value = true
    }
    const doPrintLabels = async () => {
      labelPrinting.value = true
      try {
        const labels = []
        for (const device of labelTargets.value) {
          const qr = await makeQrDataUrl(buildDeviceQrPayload(device), { size: 240 })
          labels.push({
            code: device.device_code,
            name: device.device_name,
            location: device.location,
            qr,
          })
        }
        const ok = printDeviceLabels(labels, {
          columns: labelColumns.value,
          title: '设备标签',
        })
        if (!ok) {
          ElMessage.warning('浏览器拦截了新窗口，请允许弹出窗口后重试')
          return
        }
        labelVisible.value = false
      } catch (e) {
        ElMessage.error('生成标签失败')
      } finally {
        labelPrinting.value = false
      }
    }

    const onSizeChange = () => {
      page.value = 1
      load()
    }

    const search = () => {
      page.value = 1
      load()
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
      form.serial_no = row.serial_no || ''
      form.manufacturer = row.manufacturer || ''
      form.supplier = row.supplier || ''
      form.asset_no = row.asset_no || ''
      form.department = row.department || ''
      form.production_line = row.production_line || ''
      form.criticality = row.criticality || ''
      form.commission_date = row.commission_date || ''
      form.warranty_until = row.warranty_until || ''
      form.owner = row.owner || ''
      form.validation_status = row.validation_status || ''
      dialogVisible.value = true
    }

    const openDetail = (row) => router.push(`/devices/${row.id}`)

    // ── 扫码：摄像头与扫码枪共用同一套内容解析 ─────────────
    const SCAN_FIELD_LABELS = {
      device_code: '设备编码', device_name: '设备名称',
      model: '型号/规格', location: '存放位置',
    }

    const applyScanned = (text) => {
      const parsed = parseDeviceBarcode(text)
      const fields = { ...parsed.fields }
      // 编辑时设备编码只读，扫码不覆盖它
      if (isEdit.value) delete fields.device_code
      const filled = Object.entries(fields).filter(([, value]) => value)
      if (!filled.length) {
        ElMessage.warning(isEdit.value ? '扫码结果是设备编码，编辑模式下编码不可修改' : '未识别到有效内容')
        return
      }
      filled.forEach(([key, value]) => { form[key] = value })
      ElMessage.success(`扫码已填入：${filled.map(([key]) => SCAN_FIELD_LABELS[key] || key).join('、')}`)
    }

    // 扫码枪 = 一批高速输入 + 回车结束。
    // 用 input 事件而不是 keydown：扫码枪送中文时走 insertText，没有 keydown。
    // 人工打字一般在 100ms/字以上，整批耗时远超 900ms，不会误判。
    const gun = { active: false, startAt: 0, lastAt: 0, count: 0 }
    const onScanInput = () => {
      const now = Date.now()
      if (!gun.active || now - gun.lastAt > 250) {
        gun.active = true
        gun.startAt = now
        gun.count = 0
      }
      gun.lastAt = now
      gun.count += 1
    }
    const onScanGunKey = (e) => {
      const duration = gun.lastAt - gun.startAt
      const captured = gun.active && gun.count >= 4 && duration <= 900 && Date.now() - gun.lastAt < 600
      const text = e.target.value
      gun.active = false
      if (captured) {
        e.preventDefault()
        applyScanned(text)
      }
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
          serial_no: form.serial_no || null,
          manufacturer: form.manufacturer || null,
          supplier: form.supplier || null,
          asset_no: form.asset_no || null,
          department: form.department || null,
          production_line: form.production_line || null,
          criticality: form.criticality || null,
          commission_date: form.commission_date || null,
          warranty_until: form.warranty_until || null,
          owner: form.owner || null,
          validation_status: form.validation_status || null,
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

    // ── 批量导入 ────────────────────────────────────────────
    const importVisible = ref(false)
    const importMode = ref('upsert')
    const importFile = ref(null)
    const importing = ref(false)
    const importResult = ref(null)
    const uploadRef = ref(null)

    const openImport = () => {
      importVisible.value = true
      importMode.value = 'upsert'
      importFile.value = null
      importResult.value = null
      uploadRef.value?.clearFiles()
    }

    const onImportFileChange = (uploadFile) => {
      importFile.value = uploadFile.raw || null
      importResult.value = null
    }

    const onImportExceed = () => {
      ElMessage.warning('一次只能选择一个文件，请先移除已选文件')
    }

    const downloadTemplate = async () => {
      try {
        const res = await downloadDeviceImportTemplate()
        const url = URL.createObjectURL(new Blob([res.data]))
        const link = document.createElement('a')
        link.href = url
        link.download = '设备台账导入模板.xlsx'
        link.click()
        URL.revokeObjectURL(url)
      } catch (e) {
        ElMessage.error('模板下载失败，请稍后重试')
      }
    }

    const doImport = async () => {
      if (!importFile.value) {
        ElMessage.warning('请先选择 Excel 文件')
        return
      }
      importing.value = true
      try {
        const result = await importDevices(importFile.value, importMode.value)
        importResult.value = result
        const tail = result.total_errors ? `，${result.total_errors} 行失败` : ''
        ElMessage.success(
          `导入完成：新增 ${result.created}，更新 ${result.updated}，跳过 ${result.skipped}${tail}`
        )
        await load()
      } catch (e) {
        ElMessage.error(e.response?.data?.detail || '导入失败，请检查文件格式')
      } finally {
        importing.value = false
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
      page, pageSize, total, onSizeChange, search,
      exporting, doExport,
      tableRef, selectedDevices, onSelectionChange,
      labelVisible, labelScope, labelColumns, labelPrinting, labelTargets, labelTooMany,
      openLabelPrint, doPrintLabels,
      dialogVisible, scanVisible, isEdit, editId, formRef, form, rules,
      statusOptions, statusLabel, statusTagType,
      changeDialogVisible, changeSaving, changeDevice, changeForm,
      Search, onScanInput, onScanGunKey,
      load, openCreate, openEdit, openDetail, submit, del, openChange, submitChange, applyScanned,
      importVisible, importMode, importFile, importing, importResult, uploadRef,
      openImport, onImportFileChange, onImportExceed, downloadTemplate, doImport,
    }
  },
}
</script>

<style scoped>
.devices-page {}

/* 表单分组标题 */
.form-divider {
  margin: 4px 0 16px;
}
.form-divider :deep(.el-divider__text) {
  font-size: 13px;
  color: #667085;
  background: #fff;
}

/* 批量导入 */
.import-body {
  display: flex;
  flex-direction: column;
  gap: 14px;
}
.import-tip {
  font-size: 13px;
  color: #667085;
  background: #F9FAFB;
  border: 1px solid #EAECF0;
  border-radius: 8px;
  padding: 10px 12px;
  line-height: 1.6;
}
.import-row {
  display: flex;
  align-items: flex-start;
  gap: 12px;
}
.import-label {
  width: 84px;
  flex-shrink: 0;
  font-size: 13px;
  color: #344054;
  padding-top: 7px;
}
.import-result {
  border: 1px solid #ABEFC6;
  background: #ECFDF3;
  border-radius: 8px;
  padding: 12px;
}
.import-result.has-error {
  border-color: #FECDCA;
  background: #FFFBFA;
}
.import-result-title {
  font-weight: 600;
  color: #067647;
  margin-bottom: 6px;
}
.import-result.has-error .import-result-title {
  color: #B42318;
}
.import-result-stats {
  display: flex;
  gap: 18px;
  font-size: 13px;
  color: #344054;
}
.import-result-stats .danger {
  color: #B42318;
  font-weight: 600;
}
.import-errors {
  margin-top: 8px;
  padding-top: 8px;
  border-top: 1px dashed #EAECF0;
  font-size: 12px;
  color: #B42318;
  max-height: 160px;
  overflow-y: auto;
}
.import-error-line {
  line-height: 1.7;
}
.import-error-more {
  color: #667085;
  margin-top: 4px;
}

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

/* 批量贴标（P2-3） */
.label-preview {
  padding: 12px 14px;
  background: #F9FAFB;
  border: 1px solid #EAECF0;
  border-radius: 8px;
}
.label-preview__head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  font-size: 13px;
  color: #475467;
  margin-bottom: 8px;
}
.label-warn { color: #B42318; font-size: 12px; }
.label-list { display: flex; flex-wrap: wrap; gap: 6px; max-height: 120px; overflow: auto; }
.label-chip {
  padding: 2px 8px;
  background: #fff;
  border: 1px solid #EAECF0;
  border-radius: 4px;
  font-size: 12px;
  font-family: 'Courier New', monospace;
  color: #344054;
}
.label-chip--more { color: #667085; font-family: inherit; }
.label-hint { margin: 10px 0 0; font-size: 12px; color: #667085; line-height: 1.6; }

/* 分页条（P2-1） */
.pagination-bar {
  display: flex;
  justify-content: flex-end;
  padding: 12px 16px;
  border-top: 1px solid #F4F5F7;
}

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
.device-code--link, .device-name--link { cursor: pointer; transition: opacity 0.15s; }
.device-code--link:hover { opacity: 0.72; text-decoration: underline; }

.device-name {
  font-size: 14px;
  font-weight: 500;
  color: var(--el-text-color-primary);
}
.device-name--link:hover { color: var(--el-color-primary); text-decoration: underline; }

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

/* 扫码入口 */
.code-label-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  width: 100%;
}
.code-label-row .el-button {
  height: 20px;
  font-weight: 400;
  font-size: 12px;
}
.scan-trigger {
  display: inline-flex;
  align-items: center;
  gap: 4px;
}
.scan-trigger-icon {
  width: 14px;
  height: 14px;
  flex-shrink: 0;
}
.scan-hint {
  margin-top: 6px;
  width: 100%;
  font-size: 11.5px;
  line-height: 1.6;
  color: #909399;
}
.scan-hint code {
  display: block;
  width: fit-content;
  max-width: 100%;
  margin-top: 3px;
  padding: 2px 5px;
  border-radius: 3px;
  background: #f4f6fa;
  color: #2d5be3;
  font-size: 11px;
  line-height: 1.5;
  word-break: break-all;
}
</style>

<!-- el-dialog 会 teleport 到 body，scoped 样式选不到，单独写全局规则 -->
<style>
@media (max-width: 640px) {
  .device-dialog.el-dialog {
    width: calc(100vw - 24px) !important;
    margin: 12px auto !important;
  }
}
</style>
