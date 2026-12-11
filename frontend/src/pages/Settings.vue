<template>
  <div class="settings-page">
    <div class="page-header">
      <div class="page-header-left">
        <h1 class="page-title">系统设置</h1>
        <p class="page-subtitle">修改后立即生效，仅管理员可操作</p>
      </div>
    </div>

    <!-- 业务规则 -->
    <section class="settings-card" v-loading="loading">
      <header class="settings-card__head">
        <div>
          <h2 class="settings-card__title">业务规则</h2>
          <span class="settings-card__hint">影响文档流转与借阅行为</span>
        </div>
      </header>

      <div v-for="s in businessSettings" :key="s.id" class="setting-row">
        <div class="setting-row__text">
          <div class="setting-row__label">{{ settingLabel(s.setting_key) }}</div>
          <div class="setting-row__desc">{{ s.description || '—' }}</div>
        </div>

        <div class="setting-row__control">
          <el-switch
            v-if="isBusinessSwitch(s.setting_key)"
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

      <div v-if="!loading && !businessSettings.length" class="settings-empty">
        暂无可用配置项
      </div>
    </section>

    <!-- 主动通知 -->
    <section class="settings-card" v-loading="notifyLoading">
      <header class="settings-card__head">
        <div>
          <h2 class="settings-card__title">主动通知</h2>
          <span class="settings-card__hint">
            每天 {{ notify.daily_time || '08:30' }} 自动推送到期提醒，未配置通道时不发送
          </span>
        </div>
        <div class="notify-actions">
          <el-tag
            v-for="ch in notify.channels"
            :key="ch"
            size="small"
            type="success"
            effect="light"
          >{{ notify.channel_labels?.[ch] || ch }}</el-tag>
          <el-tag v-if="!notify.channels?.length" size="small" type="info" effect="light">
            未配置通道
          </el-tag>
          <el-button size="small" :loading="previewing" @click="openPreview">预览内容</el-button>
          <el-button size="small" type="primary" :loading="sending" @click="sendNow">
            立即推送
          </el-button>
        </div>
      </header>

      <div class="notify-meta">
        <span>上次推送：{{ notify.last_sent_at || '尚未推送' }}</span>
        <span class="notify-meta__tip">
          提醒范围：30 天内到期维护 / 校准 / 复审、待审批、逾期工单、借阅超期、备件预警
        </span>
      </div>

      <div v-for="s in notifySettings" :key="s.id" class="setting-row">
        <div class="setting-row__text">
          <div class="setting-row__label">{{ settingLabel(s.setting_key) }}</div>
          <div class="setting-row__desc">{{ s.description || '—' }}</div>
        </div>

        <div class="setting-row__control">
          <el-switch
            v-if="isNotifySwitch(s.setting_key)"
            :model-value="s.setting_value === 'true'"
            :loading="savingKey === s.setting_key"
            @change="(val) => saveNotify(s.setting_key, val ? 'true' : 'false')"
          />
          <template v-else>
            <el-input
              v-model="editValues[s.setting_key]"
              :type="s.setting_key === 'smtp_password' ? 'password' : 'text'"
              :show-password="s.setting_key === 'smtp_password'"
              :placeholder="placeholderFor(s.setting_key)"
              :disabled="s.setting_key === 'notify_last_sent_at'"
              style="width: 320px;"
            />
            <el-button
              v-if="s.setting_key !== 'notify_last_sent_at'"
              type="primary"
              :loading="savingKey === s.setting_key"
              @click="saveNotify(s.setting_key, editValues[s.setting_key])"
            >
              保存
            </el-button>
          </template>
        </div>
      </div>
    </section>

    <!-- 提醒内容预览 -->
    <el-dialog v-model="previewVisible" title="提醒内容预览" width="640px">
      <div v-loading="previewing">
        <p class="preview-summary">
          共 <strong>{{ preview.total ?? 0 }}</strong> 项待处理：
          已逾期 {{ preview.counts?.overdue ?? 0 }}、今日到期 {{ preview.counts?.today ?? 0 }}、
          7 日内 {{ preview.counts?.within7 ?? 0 }}、待审批 {{ preview.counts?.approvals ?? 0 }}、
          逾期工单 {{ preview.counts?.work_orders ?? 0 }}
        </p>
        <pre class="preview-text">{{ preview.text || '暂无内容' }}</pre>
      </div>
      <template #footer>
        <el-button @click="previewVisible = false">关闭</el-button>
        <el-button type="primary" :loading="sending" @click="sendNow">立即推送</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script>
import { computed, ref, reactive, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { listSettings, updateSetting } from '../api/audit'
import {
  getNotificationConfig,
  previewNotification,
  sendNotification,
  updateNotificationConfig,
} from '../api/notifications'

// 业务规则：走通用设置接口
const BUSINESS_KEYS = [
  'approval_enabled', 'auto_approve_document', 'borrowing_enabled', 'doc_auto_active',
]
// 通知配置：固定顺序，便于按「开关 → 通道 → SMTP」理解
const NOTIFY_ORDER = [
  'notify_enabled', 'notify_daily_time', 'notify_wecom_webhook', 'notify_dingtalk_webhook',
  'notify_email_to', 'smtp_host', 'smtp_port', 'smtp_user', 'smtp_password', 'smtp_from',
  'smtp_ssl', 'notify_last_sent_at',
]

export default {
  setup() {
    const settings = ref([])
    const loading = ref(false)
    const savingKey = ref(null)
    const editValues = reactive({})

    const notify = ref({ channels: [], channel_labels: {}, daily_time: '08:30', last_sent_at: '' })
    const notifyLoading = ref(false)
    const previewVisible = ref(false)
    const previewing = ref(false)
    const preview = ref({})
    const sending = ref(false)

    const businessSettings = computed(() =>
      settings.value.filter((s) => BUSINESS_KEYS.includes(s.setting_key))
    )
    const notifySettings = computed(() => {
      const map = new Map(settings.value.map((s) => [s.setting_key, s]))
      return NOTIFY_ORDER.map((key) => map.get(key)).filter(Boolean)
    })

    const isBusinessSwitch = (key) =>
      ['approval_enabled', 'auto_approve_document', 'borrowing_enabled', 'doc_auto_active'].includes(key)
    const isNotifySwitch = (key) => ['notify_enabled', 'smtp_ssl'].includes(key)

    const settingLabel = (key) => ({
      approval_enabled: '审批流程开关',
      auto_approve_document: '文档自动生效',
      borrowing_enabled: '借阅功能开关',
      doc_auto_active: '文档自动激活',
      notify_enabled: '每日提醒推送',
      notify_daily_time: '每日推送时间',
      notify_wecom_webhook: '企业微信机器人 Webhook',
      notify_dingtalk_webhook: '钉钉机器人 Webhook',
      notify_email_to: '邮件收件人',
      smtp_host: 'SMTP 服务器',
      smtp_port: 'SMTP 端口',
      smtp_user: 'SMTP 用户名',
      smtp_password: 'SMTP 密码 / 授权码',
      smtp_from: '发件人地址',
      smtp_ssl: '使用 SSL 连接',
      notify_last_sent_at: '上次推送时间',
    }[key] || key)

    const placeholderFor = (key) => ({
      notify_wecom_webhook: 'https://qyapi.weixin.qq.com/cgi-bin/webhook/send?key=…',
      notify_dingtalk_webhook: 'https://oapi.dingtalk.com/robot/send?access_token=…',
      notify_email_to: 'qa@example.com,equipment@example.com',
      notify_daily_time: '08:30',
      smtp_host: 'smtp.exmail.qq.com',
      smtp_from: '留空则使用 SMTP 用户名',
    }[key] || '')

    const load = async () => {
      loading.value = true
      try {
        settings.value = await listSettings()
        settings.value.forEach((s) => {
          // 通知类配置以脱敏接口为准，避免密码 / Webhook 原文回填输入框
          if (!NOTIFY_ORDER.includes(s.setting_key)) {
            editValues[s.setting_key] = s.setting_value || ''
          }
        })
      } catch (e) {
        ElMessage.error('加载设置失败')
      } finally {
        loading.value = false
      }
    }

    const loadNotify = async () => {
      notifyLoading.value = true
      try {
        notify.value = await getNotificationConfig()
        Object.entries(notify.value.config || {}).forEach(([key, value]) => {
          editValues[key] = value
        })
      } catch (e) {
        ElMessage.error('加载通知配置失败')
      } finally {
        notifyLoading.value = false
      }
    }

    const saveSetting = async (key) => {
      savingKey.value = key
      try {
        await updateSetting(key, editValues[key] || '')
        ElMessage.success(`${settingLabel(key)}已保存`)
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
        ElMessage.success(`${settingLabel(key)}已保存`)
        await load()
      } catch (e) {
        ElMessage.error('保存失败')
      } finally {
        savingKey.value = null
      }
    }

    const saveNotify = async (key, value) => {
      savingKey.value = key
      try {
        await updateNotificationConfig({ [key]: value })
        ElMessage.success(`${settingLabel(key)}已保存`)
        await Promise.all([load(), loadNotify()])
      } catch (e) {
        ElMessage.error(e?.response?.data?.detail || '保存失败')
      } finally {
        savingKey.value = null
      }
    }

    const openPreview = async () => {
      previewVisible.value = true
      previewing.value = true
      try {
        preview.value = await previewNotification(30)
      } catch (e) {
        ElMessage.error('预览失败')
      } finally {
        previewing.value = false
      }
    }

    const sendNow = async () => {
      try {
        await ElMessageBox.confirm(
          '将立即把提醒汇总推送到已配置的企业微信 / 钉钉 / 邮件通道，是否继续？',
          '立即推送',
          { type: 'warning', confirmButtonText: '推送', cancelButtonText: '取消' },
        )
      } catch (e) {
        return
      }
      sending.value = true
      try {
        const res = await sendNotification({ force: true })
        if (res.sent) {
          const detail = (res.channels || [])
            .map((c) => `${c.label}${c.ok ? '成功' : `失败：${c.detail}`}`)
            .join('；')
          ElMessage.success(`推送完成（${res.total} 项）：${detail}`)
        } else {
          const failure = (res.channels || []).map((c) => `${c.label} ${c.detail}`).join('；')
          ElMessage.warning(res.message + (failure ? `：${failure}` : ''))
        }
        previewVisible.value = false
        await loadNotify()
      } catch (e) {
        ElMessage.error(e?.response?.data?.detail || '推送失败')
      } finally {
        sending.value = false
      }
    }

    onMounted(async () => {
      await load()
      await loadNotify()
    })

    return {
      settings, loading, savingKey, editValues,
      businessSettings, notifySettings, notify, notifyLoading,
      previewVisible, previewing, preview, sending,
      saveSetting, updateSwitch, saveNotify, openPreview, sendNow,
      isBusinessSwitch, isNotifySwitch, settingLabel, placeholderFor,
    }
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
  margin-bottom: 16px;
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

.notify-actions {
  display: flex;
  align-items: center;
  gap: 8px;
  flex-wrap: wrap;
  justify-content: flex-end;
}

.notify-meta {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  padding: 10px 20px;
  background: var(--gray-25, #FAFAFB);
  border-bottom: 1px solid #F4F5F7;
  font-size: 12px;
  color: var(--text-muted);
  flex-wrap: wrap;
}
.notify-meta__tip { color: var(--text-faint); }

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

.preview-summary {
  margin: 0 0 10px;
  font-size: 13px;
  color: var(--text-muted);
}
.preview-text {
  margin: 0;
  padding: 12px 14px;
  max-height: 420px;
  overflow: auto;
  background: #F9FAFB;
  border: 1px solid #EAECF0;
  border-radius: 8px;
  font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
  font-size: 12.5px;
  line-height: 1.7;
  color: #344054;
  white-space: pre-wrap;
  word-break: break-word;
}

@media (max-width: 768px) {
  /* 卡片头：按钮组换到下一行，避免说明文字被挤成窄条 */
  .settings-card__head {
    flex-direction: column;
    align-items: flex-start;
    gap: 10px;
    padding: 14px;
  }
  .notify-actions {
    width: 100%;
    justify-content: flex-start;
  }
  /* 设置行：允许换行，输入框 + 保存按钮整体落到第二行，避免被卡片裁切 */
  .setting-row {
    flex-wrap: wrap;
    align-items: flex-start;
    padding: 14px;
    gap: 10px;
  }
  .setting-row__text { flex: 1 1 180px; }
  .setting-row__control {
    flex-shrink: 0;
    flex-wrap: wrap;
    gap: 6px;
  }
  .setting-row__control .el-input { width: 140px !important; }
  .notify-meta { padding: 10px 14px; }
}
</style>
