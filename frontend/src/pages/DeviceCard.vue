<template>
  <div class="dc-page">
    <div class="dc-card">
      <div class="dc-head">
        <div class="dc-brand">设备台账信息</div>
        <el-tag v-if="device.status_label" :type="statusTagType(device.status)" size="small" effect="light">
          {{ device.status_label }}
        </el-tag>
      </div>

      <div v-loading="loading" element-loading-text="加载中">
        <template v-if="device.device_code">
          <div class="dc-hero">
            <div class="dc-code">{{ device.device_code }}</div>
            <div class="dc-name">{{ device.device_name || '—' }}</div>
          </div>

          <dl class="dc-fields">
            <div class="dc-field">
              <dt>型号 / 规格</dt>
              <dd>{{ device.model || '—' }}</dd>
            </div>
            <div class="dc-field">
              <dt>存放位置</dt>
              <dd>{{ device.location || '—' }}</dd>
            </div>
            <div class="dc-field">
              <dt>出厂序列号</dt>
              <dd>{{ device.serial_no || '—' }}</dd>
            </div>
            <div class="dc-field">
              <dt>制造商</dt>
              <dd>{{ device.manufacturer || '—' }}</dd>
            </div>
            <div class="dc-field">
              <dt>供应商</dt>
              <dd>{{ device.supplier || '—' }}</dd>
            </div>
            <div class="dc-field">
              <dt>投运日期</dt>
              <dd>{{ formatDate(device.commission_date) }}</dd>
            </div>
            <div class="dc-field">
              <dt>保修到期</dt>
              <dd>{{ formatDate(device.warranty_until) }}</dd>
            </div>
          </dl>
        </template>

        <el-empty v-else-if="!loading" description="未找到该设备，或设备已删除" />
      </div>

      <div class="dc-foot">本页仅展示设备铭牌公开信息 · 完整台账请登录系统查看</div>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { useRoute } from 'vue-router'
import { getPublicDeviceCard } from '../api/public'

const route = useRoute()
const device = ref({})
const loading = ref(true)

const formatDate = (v) => {
  if (!v) return '—'
  return String(v).slice(0, 10)
}

const statusTagType = (s) =>
  ({ active: 'success', maintenance: 'warning', repair: 'danger' }[s] || 'info')

onMounted(async () => {
  const code = String(route.params.code || '').trim()
  if (!code) {
    loading.value = false
    return
  }
  try {
    device.value = await getPublicDeviceCard(code)
  } catch (e) {
    device.value = {}
  } finally {
    loading.value = false
  }
})
</script>

<style scoped>
.dc-page {
  min-height: 100vh;
  box-sizing: border-box;
  padding: 24px 16px;
  background: linear-gradient(160deg, #f2f6fc 0%, #eaf0f9 100%);
  display: flex;
  align-items: flex-start;
  justify-content: center;
  font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', 'Microsoft YaHei', sans-serif;
}
.dc-card {
  width: 100%;
  max-width: 480px;
  background: #fff;
  border-radius: 14px;
  box-shadow: 0 8px 30px rgba(16, 34, 68, 0.1);
  overflow: hidden;
}
.dc-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 18px 20px;
  background: #1d4ed8;
  color: #fff;
}
.dc-brand {
  font-size: 16px;
  font-weight: 700;
  letter-spacing: 0.5px;
}
.dc-hero {
  padding: 22px 20px 16px;
  border-bottom: 1px solid #eef1f5;
}
.dc-code {
  font-family: 'Courier New', monospace;
  font-size: 22px;
  font-weight: 700;
  color: #111827;
  word-break: break-all;
}
.dc-name {
  margin-top: 6px;
  font-size: 15px;
  color: #475467;
  line-height: 1.5;
}
.dc-fields {
  margin: 0;
  padding: 8px 20px 12px;
}
.dc-field {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 16px;
  padding: 11px 0;
  border-bottom: 1px dashed #eef1f5;
}
.dc-field:last-child {
  border-bottom: none;
}
.dc-field dt {
  flex: 0 0 auto;
  font-size: 13px;
  color: #98a2b3;
}
.dc-field dd {
  margin: 0;
  flex: 1 1 auto;
  text-align: right;
  font-size: 14px;
  color: #1d2939;
  word-break: break-all;
}
.dc-foot {
  padding: 14px 20px;
  font-size: 12px;
  color: #98a2b3;
  text-align: center;
  background: #fafbfc;
  border-top: 1px solid #eef1f5;
}
</style>
