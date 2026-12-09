<template>
  <div class="settings-page">
    <div class="page-header">
      <div class="page-header-left">
        <h1 class="page-title">系统设置</h1>
        <p class="page-subtitle">修改后立即生效，仅管理员可操作</p>
      </div>
    </div>

    <section class="settings-card" v-loading="loading">
      <header class="settings-card__head">
        <h2 class="settings-card__title">业务规则</h2>
        <span class="settings-card__hint">影响文档流转与借阅行为</span>
      </header>

      <div v-for="s in settings" :key="s.id" class="setting-row">
        <div class="setting-row__text">
          <div class="setting-row__label">{{ settingLabel(s.setting_key) }}</div>
          <div class="setting-row__desc">{{ s.description || '—' }}</div>
        </div>

        <div class="setting-row__control">
          <el-switch
            v-if="isSwitch(s.setting_key)"
            :model-value="s.setting_value === 'true'"
            :loading="savingKey === s.setting_key"
            @change="(val) => updateSwitch(s.setting_key, val)"
          />
          <template v-else>
            <el-input v-model="editValues[s.setting_key]" style="width: 260px;" />
            <el-button
              type="primary"
              :loading="savingKey === s.setting_key"
              @click="saveSetting(s.setting_key)"
            >
              保存
            </el-button>
          </template>
        </div>
      </div>

      <div v-if="!loading && !settings.length" class="settings-empty">
        暂无可用配置项
      </div>
    </section>
  </div>
</template>

<script>
import { ref, reactive, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import { listSettings, updateSetting } from '../api/audit'

export default {
  setup() {
    const settings = ref([])
    const loading = ref(false)
    const savingKey = ref(null)
    const editValues = reactive({})

    const isSwitch = (key) => ['approval_enabled', 'auto_approve_document', 'borrowing_enabled', 'doc_auto_active'].includes(key)

    const settingLabel = (key) => ({
      approval_enabled: '审批流程开关',
      auto_approve_document: '文档自动生效',
      borrowing_enabled: '借阅功能开关',
      doc_auto_active: '文档自动激活',
    }[key] || key)

    const load = async () => {
      loading.value = true
      try {
        settings.value = await listSettings()
        settings.value.forEach((s) => {
          editValues[s.setting_key] = s.setting_value || ''
        })
      } catch (e) {
        ElMessage.error('加载设置失败')
      } finally {
        loading.value = false
      }
    }

    const saveSetting = async (key) => {
      savingKey.value = key
      try {
        await updateSetting(key, editValues[key] || '')
        ElMessage.success(`设置 ${key} 已保存`)
      } catch (e) {
        ElMessage.error('保存失败')
      } finally {
        savingKey.value = null
      }
    }

    const updateSwitch = async (key, val) => {
      savingKey.value = key
      try {
        await updateSetting(key, val ? 'true' : 'false')
        ElMessage.success(`设置 ${key} 已保存`)
        await load()
      } catch (e) {
        ElMessage.error('保存失败')
      } finally {
        savingKey.value = null
      }
    }

    onMounted(load)
    return { settings, loading, savingKey, editValues, saveSetting, updateSwitch, isSwitch, settingLabel }
  },
}
</script>

<style scoped>
.settings-card {
  max-width: 880px;
  background: var(--surface-card);
  border: 1px solid var(--border-subtle);
  border-radius: var(--radius-lg);
  box-shadow: var(--shadow-sm);
  overflow: hidden;
}

.settings-card__head {
  display: flex;
  align-items: baseline;
  justify-content: space-between;
  gap: 12px;
  padding: 16px 20px 14px;
  border-bottom: 1px solid var(--border-subtle);
}

.settings-card__title {
  margin: 0;
  font-size: 14.5px;
  font-weight: 600;
  color: var(--text-strong);
}

.settings-card__hint {
  font-size: 12px;
  color: var(--text-faint);
}

.setting-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 24px;
  padding: 16px 20px;
  border-bottom: 1px solid #F4F5F7;
  transition: background 0.14s ease;
}

.setting-row:last-child { border-bottom: none; }
.setting-row:hover { background: var(--gray-25); }

.setting-row__text {
  min-width: 0;
  display: flex;
  flex-direction: column;
  gap: 3px;
}

.setting-row__label {
  font-size: 13.5px;
  font-weight: 600;
  color: var(--text-strong);
  line-height: 1.4;
}

.setting-row__desc {
  font-size: 12.5px;
  color: var(--text-muted);
  line-height: 1.5;
}

.setting-row__control {
  display: flex;
  align-items: center;
  gap: 8px;
  flex-shrink: 0;
}

.settings-empty {
  padding: 40px 20px;
  text-align: center;
  font-size: 13px;
  color: var(--text-faint);
}

@media (max-width: 768px) {
  .setting-row {
    align-items: flex-start;
    padding: 14px;
    gap: 12px;
  }
  .setting-row__control { flex-shrink: 0; }
  .setting-row__control .el-input { width: 140px !important; }
}
</style>
