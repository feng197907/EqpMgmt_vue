<template>
  <div>
    <div class="page-header">
      <div class="page-header-left">
        <h1 class="page-title">备件管理</h1>
        <p class="page-subtitle">备件库存、入库领用与成本核算</p>
      </div>
      <div class="page-header-right">
        <el-button @click="openStats">成本统计</el-button>
        <el-button @click="exportParts">导出 Excel</el-button>
        <el-button type="primary" @click="openCreate">
          <el-icon><Plus /></el-icon> 新增备件
        </el-button>
      </div>
    </div>

    <!-- Filter -->
    <el-card class="form-card">
      <el-form :inline="true">
        <el-form-item label="关键字">
          <el-input v-model="filters.search" placeholder="名称/编码/规格/品牌" clearable style="width:200px;" @keyup.enter="load" />
        </el-form-item>
        <el-form-item label="分类">
          <el-select v-model="filters.category" placeholder="全部" clearable style="width:140px;">
            <el-option v-for="c in categories" :key="c[0]" :label="c[1]" :value="c[0]" />
          </el-select>
        </el-form-item>
        <el-form-item label="库存">
          <el-select v-model="filters.stock" placeholder="全部" clearable style="width:130px;">
            <el-option label="正常" value="normal" />
            <el-option label="库存不足" value="low" />
            <el-option label="缺货" value="out" />
            <el-option label="超量" value="over" />
          </el-select>
        </el-form-item>
        <el-form-item>
          <el-button type="primary" @click="load">查询</el-button>
        </el-form-item>
      </el-form>
    </el-card>

    <!-- Table -->
    <el-card>
      <el-table :data="parts" stripe v-loading="loading">
        <template #empty>
          <div class="table-empty">
            <div class="table-empty__icon">
              <el-icon><Box /></el-icon>
            </div>
            <p class="table-empty__title">备件台账尚未建立</p>
            <p class="table-empty__desc">录入常用备件与安全库存，低于阈值时自动预警</p>
            <el-button type="primary" @click="openCreate">新增备件</el-button>
          </div>
        </template>
        <el-table-column prop="code" label="编码" width="140" />
        <el-table-column prop="name" label="名称 / 规格" min-width="200">
          <template #default="{ row }">
            <div class="cell-main">{{ row.name }}</div>
            <div class="cell-sub">{{ row.specification || '—' }}</div>
          </template>
        </el-table-column>
        <el-table-column label="分类" width="88">
          <template #default="{ row }">{{ categoryLabel(row.category) }}</template>
        </el-table-column>
        <el-table-column prop="unit" label="单位" width="56" />
        <el-table-column label="当前库存" width="88">
          <template #default="{ row }">
            <span :style="{ color: row.current_stock <= 0 ? '#F56C6C' : row.current_stock <= row.safety_stock_min ? '#E6A23C' : '#333', fontWeight: row.current_stock <= row.safety_stock_min ? 'bold' : 'normal' }">
              {{ row.current_stock }}
            </span>
          </template>
        </el-table-column>
        <el-table-column prop="safety_stock_min" label="安全库存" width="88" />
        <el-table-column label="均价" width="80">
          <template #default="{ row }">{{ row.weighted_avg_price?.toFixed(2) || '0.00' }}</template>
        </el-table-column>
        <el-table-column label="状态" width="72">
          <template #default="{ row }">
            <el-tag :type="row.is_active ? 'success' : 'info'" size="small">{{ row.is_active ? '启用' : '停用' }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="224" fixed="right">
          <template #default="{ row }">
            <el-button link type="primary" @click="openInbound(row)">入库</el-button>
            <el-button link type="warning" @click="openConsume(row)">消耗</el-button>
            <el-button link type="primary" @click="openEdit(row)">编辑</el-button>
            <el-button link type="danger" @click="del(row.id)">删除</el-button>
          </template>
        </el-table-column>
      </el-table>
    </el-card>

    <!-- Create/Edit Dialog -->
    <el-dialog v-model="dialogVisible" :title="isEdit ? '编辑备件' : '新增备件'" width="600px" :close-on-click-modal="false">
      <el-form ref="formRef" :model="form" :rules="rules" label-width="80px">
        <el-row :gutter="16">
          <el-col :span="12">
            <el-form-item label="名称" prop="name">
              <el-input v-model="form.name" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="分类" prop="category">
              <el-select v-model="form.category" style="width:100%;">
                <el-option v-for="c in categories" :key="c[0]" :label="c[1]" :value="c[0]" />
              </el-select>
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="16">
          <el-col :span="12">
            <el-form-item label="规格">
              <el-input v-model="form.specification" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="单位">
              <el-input v-model="form.unit" />
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="16">
          <el-col :span="8">
            <el-form-item label="品牌">
              <el-input v-model="form.brand" />
            </el-form-item>
          </el-col>
          <el-col :span="8">
            <el-form-item label="安全下限" label-width="80px">
              <el-input-number v-model="form.safety_stock_min" :min="0" style="width:100%;" />
            </el-form-item>
          </el-col>
          <el-col :span="8">
            <el-form-item label="安全上限" label-width="80px">
              <el-input-number v-model="form.safety_stock_max" :min="0" style="width:100%;" />
            </el-form-item>
          </el-col>
        </el-row>
        <el-form-item label="供应商">
          <el-input v-model="form.supplier_name" placeholder="供应商名称" />
        </el-form-item>
        <el-row :gutter="16">
          <el-col :span="12">
            <el-form-item label="联系人">
              <el-input v-model="form.supplier_contact" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="电话">
              <el-input v-model="form.supplier_phone" />
            </el-form-item>
          </el-col>
        </el-row>
        <el-form-item label="备注">
          <el-input v-model="form.remark" type="textarea" :rows="2" />
        </el-form-item>
        <el-form-item v-if="isEdit" label="启用状态">
          <el-switch v-model="form.is_active" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible = false">取消</el-button>
        <el-button type="primary" :loading="saving" @click="submit">保存</el-button>
      </template>
    </el-dialog>

    <!-- Inbound Dialog -->
    <el-dialog v-model="inboundVisible" title="备件入库" width="420px" :close-on-click-modal="false">
      <p style="color:#666;margin-top:0;">备件：{{ currentPart?.code }} {{ currentPart?.name }}</p>
      <el-form :model="inboundForm" label-width="80px">
        <el-form-item label="数量" required>
          <el-input-number v-model="inboundForm.quantity" :min="1" :max="99999" />
        </el-form-item>
        <el-form-item label="单价">
          <el-input-number v-model="inboundForm.unit_price" :min="0" :precision="2" />
        </el-form-item>
        <el-form-item label="批次号">
          <el-input v-model="inboundForm.batch_no" />
        </el-form-item>
        <el-form-item label="日期">
          <el-input v-model="inboundForm.inbound_date" placeholder="YYYY-MM-DD" />
        </el-form-item>
        <el-form-item label="备注">
          <el-input v-model="inboundForm.remark" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="inboundVisible = false">取消</el-button>
        <el-button type="primary" :loading="inbounding" @click="doInbound">确认入库</el-button>
      </template>
    </el-dialog>

    <!-- Consume Dialog -->
    <el-dialog v-model="consumeVisible" title="备件消耗" width="420px" :close-on-click-modal="false">
      <p style="color:#666;margin-top:0;">
        备件：{{ currentPart?.code }} {{ currentPart?.name }}
        <span style="color:#999;">（当前库存：{{ currentPart?.current_stock }}）</span>
      </p>
      <el-form :model="consumeForm" label-width="80px">
        <el-form-item label="数量" required>
          <el-input-number v-model="consumeForm.quantity" :min="1" :max="currentPart?.current_stock || 1" />
        </el-form-item>
        <el-form-item label="批次号">
          <el-input v-model="consumeForm.batch_no" />
        </el-form-item>
        <el-form-item label="备注">
          <el-input v-model="consumeForm.remark" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="consumeVisible = false">取消</el-button>
        <el-button type="warning" :loading="consuming" @click="doConsume">确认消耗</el-button>
      </template>
    </el-dialog>

    <!-- 成本统计弹窗 -->
    <el-dialog v-model="statsVisible" title="备件消耗成本统计" width="720px">
      <el-form :inline="true">
        <el-form-item label="开始日期">
          <el-date-picker v-model="statsRange[0]" type="date" value-format="YYYY-MM-DD" placeholder="开始" style="width:150px;" />
        </el-form-item>
        <el-form-item label="结束日期">
          <el-date-picker v-model="statsRange[1]" type="date" value-format="YYYY-MM-DD" placeholder="结束" style="width:150px;" />
        </el-form-item>
        <el-form-item>
          <el-button type="primary" @click="loadStats">查询</el-button>
        </el-form-item>
      </el-form>
      <el-row :gutter="16" style="margin-top:20px;margin-bottom:16px;">
        <el-col :span="12">
          <el-card shadow="never"><div style="font-size:22px;font-weight:600;">¥{{ stats.total_cost || 0 }}</div><div style="color:#909399;">消耗总成本</div></el-card>
        </el-col>
        <el-col :span="12">
          <el-card shadow="never"><div style="font-size:22px;font-weight:600;">{{ stats.record_count || 0 }}</div><div style="color:#909399;">消耗记录数</div></el-card>
        </el-col>
      </el-row>
      <el-table :data="stats.by_part || []" stripe size="small" empty-text="暂无消耗数据">
        <el-table-column prop="part_name" label="备件名称" min-width="160" />
        <el-table-column prop="quantity" label="消耗数量" width="110" />
        <el-table-column prop="cost" label="成本" width="120">
          <template #default="{ row }">¥{{ row.cost }}</template>
        </el-table-column>
      </el-table>
    </el-dialog>
  </div>
</template>

<style scoped>
.cell-main {
  font-size: 13px;
  color: var(--el-text-color-primary);
  line-height: 1.4;
}
.cell-sub {
  font-size: 11px;
  color: var(--el-text-color-secondary);
  line-height: 1.4;
}
:deep(.el-table .el-button.is-link + .el-button.is-link) {
  margin-left: 10px;
}
</style>

<script>
import { ref, reactive, onMounted } from 'vue'
import { Plus, Box } from '@element-plus/icons-vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import {
  listSpareParts, createSparePart, updateSparePart, deleteSparePart,
  inboundSparePart, consumeSparePart, getSpareStats, exportSpareParts,
} from '../api/spare_parts'

const categories = [
  ['mechanical', '机械件'],
  ['electrical', '电气件'],
  ['seal', '密封件'],
  ['filter', '过滤耗材'],
  ['lubricant', '润滑油脂'],
  ['other', '其他'],
]

export default {
  components: { Plus, Box },
  setup() {
    const parts = ref([])
    const loading = ref(false)
    const saving = ref(false)
    const inbounding = ref(false)
    const consuming = ref(false)
    const dialogVisible = ref(false)
    const inboundVisible = ref(false)
    const consumeVisible = ref(false)
    const statsVisible = ref(false)
    const statsRange = ref([])
    const stats = reactive({ total_cost: 0, record_count: 0, by_part: [] })
    const isEdit = ref(false)
    const editId = ref(null)
    const currentPart = ref(null)
    const formRef = ref(null)

    const filters = reactive({ search: '', category: '', stock: '' })

    const emptyForm = () => ({
      name: '', category: 'other', specification: '', unit: '个', brand: '',
      safety_stock_min: 0, safety_stock_max: 9999,
      supplier_name: '', supplier_contact: '', supplier_phone: '', remark: '',
      is_active: true,
    })
    const form = reactive(emptyForm())

    const inboundForm = reactive({ quantity: 1, unit_price: 0, batch_no: '', inbound_date: '', remark: '' })
    const consumeForm = reactive({ quantity: 1, batch_no: '', remark: '' })

    const rules = {
      name: [{ required: true, message: '请输入名称', trigger: 'blur' }],
      category: [{ required: true, message: '请选择分类', trigger: 'change' }],
    }

    const categoryLabel = (v) => {
      const item = categories.find((c) => c[0] === v)
      return item ? item[1] : v
    }

    const resetForm = () => {
      Object.assign(form, emptyForm())
      editId.value = null
      isEdit.value = false
    }

    const load = async () => {
      loading.value = true
      try {
        const params = {}
        if (filters.search) params.search = filters.search
        if (filters.category) params.category = filters.category
        if (filters.stock) params.stock_filter = filters.stock
        parts.value = await listSpareParts(params)
      } catch (e) {
        ElMessage.error('加载备件列表失败')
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
      form.name = row.name
      form.category = row.category
      form.specification = row.specification || ''
      form.unit = row.unit || '个'
      form.brand = row.brand || ''
      form.safety_stock_min = row.safety_stock_min
      form.safety_stock_max = row.safety_stock_max
      form.supplier_name = row.supplier_name || ''
      form.supplier_contact = row.supplier_contact || ''
      form.supplier_phone = row.supplier_phone || ''
      form.remark = row.remark || ''
      form.is_active = row.is_active
      dialogVisible.value = true
    }

    const submit = async () => {
      const valid = await formRef.value.validate().catch(() => false)
      if (!valid) return
      saving.value = true
      try {
        const payload = { ...form }
        delete payload.is_active
        if (isEdit.value) {
          payload.is_active = form.is_active
          await updateSparePart(editId.value, payload)
          ElMessage.success('备件已更新')
        } else {
          await createSparePart(payload)
          ElMessage.success('备件已创建')
        }
        dialogVisible.value = false
        await load()
      } catch (e) {
        ElMessage.error(e.response?.data?.detail || '操作失败')
      } finally {
        saving.value = false
      }
    }

    const del = async (id) => {
      try {
        await ElMessageBox.confirm('确认删除该备件？', '警告', { type: 'error' })
        await deleteSparePart(id)
        ElMessage.success('已删除')
        await load()
      } catch (e) { /* cancelled */ }
    }

    const openInbound = (row) => {
      currentPart.value = row
      inboundForm.quantity = 1
      inboundForm.unit_price = row.weighted_avg_price || 0
      inboundForm.batch_no = ''
      inboundForm.inbound_date = new Date().toISOString().split('T')[0]
      inboundForm.remark = ''
      inboundVisible.value = true
    }

    const doInbound = async () => {
      if (inboundForm.quantity <= 0) { ElMessage.warning('请输入数量'); return }
      inbounding.value = true
      try {
        await inboundSparePart(currentPart.value.id, { ...inboundForm })
        ElMessage.success('入库成功')
        inboundVisible.value = false
        await load()
      } catch (e) {
        ElMessage.error(e.response?.data?.detail || '入库失败')
      } finally {
        inbounding.value = false
      }
    }

    const openConsume = (row) => {
      currentPart.value = row
      consumeForm.quantity = 1
      consumeForm.batch_no = ''
      consumeForm.remark = ''
      consumeVisible.value = true
    }

    const doConsume = async () => {
      if (consumeForm.quantity <= 0) { ElMessage.warning('请输入数量'); return }
      consuming.value = true
      try {
        await consumeSparePart(currentPart.value.id, { ...consumeForm })
        ElMessage.success('消耗记录已提交')
        consumeVisible.value = false
        await load()
      } catch (e) {
        ElMessage.error(e.response?.data?.detail || '消耗失败')
      } finally {
        consuming.value = false
      }
    }

    // 成本统计与导出
    const openStats = () => {
      statsVisible.value = true
      loadStats()
    }
    const loadStats = async () => {
      try {
        const params = {}
        if (statsRange.value?.[0]) params.start_date = statsRange.value[0]
        if (statsRange.value?.[1]) params.end_date = statsRange.value[1]
        const data = await getSpareStats(params)
        Object.assign(stats, data)
      } catch (e) {
        ElMessage.error('加载成本统计失败')
      }
    }
    const exportParts = async () => {
      try {
        const params = {}
        if (filters.search) params.search = filters.search
        if (filters.category) params.category = filters.category
        if (filters.stock) params.stock_filter = filters.stock
        await exportSpareParts(params)
        ElMessage.success('备件列表已导出')
      } catch (e) {
        ElMessage.error('导出失败')
      }
    }

    onMounted(() => load())

    return {
      parts, loading, saving, inbounding, consuming, filters,
      dialogVisible, inboundVisible, consumeVisible, statsVisible, statsRange, stats,
      isEdit, editId,
      currentPart, formRef, form, inboundForm, consumeForm, rules,
      categories, categoryLabel,
      load, openCreate, openEdit, submit, del,
      openInbound, doInbound, openConsume, doConsume,
      openStats, loadStats, exportParts,
    }
  },
}
</script>
