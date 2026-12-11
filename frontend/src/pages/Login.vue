<template>
  <div class="login-shell">
    <!-- 左侧品牌区 -->
    <div class="login-brand">
      <div class="login-brand-inner">
        <div class="brand-top">
          <div class="brand-mark">
            <svg width="16" height="16" viewBox="0 0 16 16" fill="none" aria-hidden="true">
              <rect width="6.4" height="6.4" rx="1.6" fill="currentColor" />
              <rect x="9.6" width="6.4" height="6.4" rx="1.6" fill="currentColor" opacity="0.55" />
              <rect y="9.6" width="6.4" height="6.4" rx="1.6" fill="currentColor" opacity="0.55" />
              <rect x="9.6" y="9.6" width="6.4" height="6.4" rx="1.6" fill="currentColor" opacity="0.25" />
            </svg>
          </div>
          <span class="brand-top-name">DMS</span>
          <span class="brand-top-divider"></span>
          <span class="brand-top-sub">设备文档管理系统</span>
        </div>

        <div class="brand-main">
          <p class="brand-eyebrow">Equipment Lifecycle</p>
          <h1 class="brand-title">设备全生命周期<br />在一个系统里完成</h1>
          <p class="brand-desc">
            从入库验收、文档审批到校准提醒与电子签名，
            每一步操作都可追溯、可审计。
          </p>
        </div>

        <div class="brand-facts">
          <div class="brand-fact" v-for="f in features" :key="f.label">
            <span class="brand-fact-label">{{ f.label }}</span>
            <span class="brand-fact-text">{{ f.text }}</span>
          </div>
        </div>
      </div>

      <!-- 背景：网格 + 光晕 -->
      <div class="brand-decor" aria-hidden="true"></div>
    </div>

    <!-- 右侧登录区 -->
    <div class="login-form-area">
      <!-- 提交中：01 旋转圆环遮罩 -->
      <div v-if="loading" class="login-loading" role="status" aria-live="polite">
        <span class="dms-loader-ring" style="--size: 46px;"></span>
        <p>正在验证账号…</p>
      </div>

      <div class="login-form-card">
        <div class="login-form-header">
          <h2>欢迎登录</h2>
          <p>请输入账号和密码</p>
        </div>

        <el-form
          :model="form"
          ref="formRef"
          class="login-form"
          @keyup.enter="onSubmit"
        >
          <div class="login-field">
            <label class="login-label">用户名</label>
            <el-input
              v-model="form.username"
              placeholder="请输入用户名"
              size="large"
              clearable
              :prefix-icon="User"
            />
          </div>

          <div class="login-field">
            <label class="login-label">密码</label>
            <el-input
              v-model="form.password"
              placeholder="请输入密码"
              size="large"
              show-password
              :prefix-icon="Lock"
            />
          </div>

          <el-alert
            v-if="error"
            :title="error"
            type="error"
            show-icon
            :closable="false"
            style="margin-bottom: 16px; border-radius: 8px;"
          />

          <el-button
            type="primary"
            size="large"
            class="login-submit-btn"
            :loading="loading"
            @click="onSubmit"
          >
            {{ loading ? '登录中...' : '登 录' }}
          </el-button>
        </el-form>

        <!-- 忘记密码链接 -->
        <div class="login-forgot">
          <el-button link type="primary" class="forgot-link" @click="forgotVisible = true">
            <el-icon class="forgot-icon"><QuestionFilled /></el-icon>
            忘记密码？
          </el-button>
        </div>

        <div class="login-footer">
          <span>DMS v2.0</span>
          <span class="login-footer-dot">·</span>
          <span>工业设备管理平台</span>
        </div>
      </div>
    </div>

    <!-- ── 忘记密码弹窗 ────────────────────────────────── -->
    <el-dialog
      v-model="forgotVisible"
      title="忘记密码"
      width="420px"
      :close-on-click-modal="false"
      class="forgot-dialog"
      @closed="resetForgotForm"
    >
      <!-- 未提交状态 -->
      <div v-if="!forgotSubmitted" class="forgot-dialog-body">
        <div class="forgot-dialog-icon">
          <el-icon size="36" color="#2D5BE3"><Lock /></el-icon>
        </div>
        <p class="forgot-dialog-tip">
          请输入您的登录用户名，系统将通知管理员为您重置密码。<br/>
          重置完成后请联系管理员获取新密码。
        </p>

        <el-form ref="forgotFormRef" :model="forgotForm" :rules="forgotRules">
          <el-form-item prop="username">
            <el-input
              v-model="forgotForm.username"
              placeholder="请输入用户名"
              size="large"
              clearable
              :prefix-icon="User"
              @keyup.enter="submitForgot"
            />
          </el-form-item>
        </el-form>

        <el-alert
          v-if="forgotError"
          :title="forgotError"
          type="error"
          show-icon
          :closable="false"
          style="margin-bottom: 0; border-radius: 8px;"
        />
      </div>

      <!-- 提交成功状态 -->
      <div v-else class="forgot-success-body">
        <div class="forgot-success-icon">
          <el-icon size="48" color="#22c55e"><CircleCheck /></el-icon>
        </div>
        <h3 class="forgot-success-title">申请已提交</h3>
        <p class="forgot-success-tip">
          您的密码重置申请已成功提交。<br/>
          请联系系统管理员，告知其您的用户名：<br/>
          <strong class="forgot-success-username">{{ forgotForm.username }}</strong>
        </p>
        <p class="forgot-success-note">
          管理员处理后将为您提供新密码，请妥善保管。
        </p>
      </div>

      <!-- 统一 footer：根据 forgotSubmitted 状态切换按钮 -->
      <template #footer>
        <div v-if="!forgotSubmitted">
          <el-button @click="forgotVisible = false">取消</el-button>
          <el-button
            type="primary"
            :loading="forgotLoading"
            @click="submitForgot"
            style="min-width: 100px;"
          >
            {{ forgotLoading ? '提交中...' : '提交申请' }}
          </el-button>
        </div>
        <div v-else>
          <el-button type="primary" @click="forgotVisible = false" style="min-width: 120px;">
            我知道了
          </el-button>
        </div>
      </template>
    </el-dialog>
  </div>
</template>

<script>
import { ref, reactive } from 'vue'
import { useRouter } from 'vue-router'
import axios from 'axios'
import api, { login } from '../api/auth'
import { clearPermissions, setCurrentUser } from '../utils/permissions'
import { User, Lock, QuestionFilled, CircleCheck } from '@element-plus/icons-vue'

export default {
  name: 'LoginPage',
  components: { User, Lock, QuestionFilled, CircleCheck },
  setup() {
    const form = ref({ username: '', password: '' })
    const error = ref('')
    const loading = ref(false)
    const router = useRouter()

    // 忘记密码相关
    const forgotVisible = ref(false)
    const forgotSubmitted = ref(false)
    const forgotLoading = ref(false)
    const forgotError = ref('')
    const forgotFormRef = ref(null)
    const forgotForm = reactive({ username: '' })
    const forgotRules = {
      username: [{ required: true, message: '请输入用户名', trigger: 'blur' }],
    }

    const features = [
      { label: '设备台账', text: '一机一档，状态可查' },
      { label: '文档审批', text: '版本受控，流转留痕' },
      { label: '校准提醒', text: '到期预警，责任到人' },
      { label: '电子签名', text: '符合 21 CFR Part 11' },
    ]

    const onSubmit = async () => {
      if (!form.value.username || !form.value.password) {
        error.value = '请输入用户名和密码'
        return
      }
      error.value = ''
      loading.value = true
      try {
        const res = await login(form.value.username, form.value.password)
        const token = res.access_token
        const refresh = res.refresh_token
        localStorage.setItem('access_token', token)
        if (refresh) localStorage.setItem('refresh_token', refresh)
        const authHeader = `Bearer ${token}`
        axios.defaults.headers.common['Authorization'] = authHeader
        api.defaults.headers.common['Authorization'] = authHeader

        // 先清掉上一个账号残留的权限缓存，再拉取当前账号的权限；
        // 否则新账号首屏会沿用旧菜单，必须手动刷新才能恢复。
        clearPermissions()
        try {
          const me = await api.get('/api/v1/auth/me')
          setCurrentUser({ role: me.data?.role, permissions: me.data?.permissions })
        } catch {
          // 拉取失败不阻塞登录，Layout 挂载后还会再拉一次
        }

        router.push('/dashboard')
      } catch (e) {
        const detail = e.response?.data?.detail
        if (e.code === 'ERR_NETWORK' || !e.response) {
          error.value = '无法连接到后端服务，请确认后端已启动'
        } else {
          error.value = detail || '用户名或密码错误'
        }
      } finally {
        loading.value = false
      }
    }

    const resetForgotForm = () => {
      forgotForm.username = ''
      forgotError.value = ''
      forgotSubmitted.value = false
      forgotFormRef.value?.resetFields()
    }

    const submitForgot = async () => {
      const valid = await forgotFormRef.value?.validate().catch(() => false)
      if (!valid) return

      forgotError.value = ''
      forgotLoading.value = true
      try {
        await axios.post(
          `${import.meta.env.VITE_API_BASE || ''}/api/v1/password/request-reset`,
          { username: forgotForm.username }
        )
        forgotSubmitted.value = true
      } catch (e) {
        const detail = e.response?.data?.detail
        if (e.code === 'ERR_NETWORK' || !e.response) {
          forgotError.value = '无法连接服务器，请稍后重试'
        } else {
          forgotError.value = detail || '提交失败，请稍后重试'
        }
      } finally {
        forgotLoading.value = false
      }
    }

    return {
      form, error, loading, features, onSubmit,
      forgotVisible, forgotSubmitted, forgotLoading, forgotError,
      forgotFormRef, forgotForm, forgotRules,
      resetForgotForm, submitForgot,
      User, Lock, QuestionFilled, CircleCheck,
    }
  },
}
</script>

<style scoped>
.login-shell {
  min-height: 100vh;
  display: flex;
  background: #fff;
}

/* ── 左侧品牌区 ───────────────────── */
.login-brand {
  flex: 1 1 auto;
  min-width: 0;
  position: relative;
  overflow: hidden;
  background: #0B1120;
  display: flex;
  align-items: stretch;
  padding: 64px;
}

/* 网格底纹 + 右上光晕：构成"控制台"的秩序感 */
.brand-decor {
  position: absolute;
  inset: 0;
  background-image:
    linear-gradient(to right, rgba(255, 255, 255, 0.032) 1px, transparent 1px),
    linear-gradient(to bottom, rgba(255, 255, 255, 0.032) 1px, transparent 1px);
  background-size: 48px 48px;
  -webkit-mask-image: radial-gradient(ellipse 85% 70% at 32% 42%, #000 35%, transparent 100%);
  mask-image: radial-gradient(ellipse 85% 70% at 32% 42%, #000 35%, transparent 100%);
}

/* 光晕单独一张层：不能挂在 .brand-decor 上，mask 会把伪元素一起裁掉 */
.login-brand::after {
  content: '';
  position: absolute;
  z-index: 1;
  top: -190px;
  right: -160px;
  width: 680px;
  height: 680px;
  border-radius: 50%;
  background: radial-gradient(circle, rgba(45, 91, 227, 0.32) 0%, rgba(45, 91, 227, 0) 68%);
  pointer-events: none;
}

.login-brand-inner {
  position: relative;
  z-index: 2;
  width: 100%;
  max-width: 560px;
  margin: 0 auto;
  display: flex;
  flex-direction: column;
  justify-content: space-between;
  gap: 40px;
}

/* 顶部标识 */
.brand-top {
  display: flex;
  align-items: center;
  gap: 10px;
}

.brand-mark {
  width: 30px;
  height: 30px;
  border-radius: 8px;
  display: flex;
  align-items: center;
  justify-content: center;
  background: rgba(255, 255, 255, 0.1);
  border: 1px solid rgba(255, 255, 255, 0.12);
  color: #fff;
  flex-shrink: 0;
}

.brand-top-name {
  font-size: 14px;
  font-weight: 700;
  color: #fff;
  letter-spacing: 1.2px;
}

.brand-top-divider {
  width: 1px;
  height: 12px;
  background: rgba(255, 255, 255, 0.18);
}

.brand-top-sub {
  font-size: 12.5px;
  color: rgba(152, 162, 179, 0.9);
}

/* 主标语 */
.brand-main { display: flex; flex-direction: column; }

.brand-eyebrow {
  margin: 0 0 18px;
  font-size: 11px;
  font-weight: 600;
  letter-spacing: 2.4px;
  text-transform: uppercase;
  color: #6C8CEB;
}

.brand-title {
  margin: 0 0 20px;
  font-size: 38px;
  line-height: 1.28;
  font-weight: 700;
  letter-spacing: -1.2px;
  color: #F8FAFC;
}

.brand-desc {
  margin: 0;
  max-width: 400px;
  font-size: 14.5px;
  line-height: 1.75;
  color: rgba(152, 162, 179, 0.95);
}

/* 能力清单：2×2 细线网格 */
.brand-facts {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 1px;
  background: rgba(255, 255, 255, 0.08);
  border: 1px solid rgba(255, 255, 255, 0.09);
  border-radius: 14px;
  overflow: hidden;
}

.brand-fact {
  display: flex;
  flex-direction: column;
  gap: 5px;
  padding: 18px 20px;
  background: #0B1120;
}

.brand-fact-label {
  font-size: 10.5px;
  font-weight: 600;
  letter-spacing: 1px;
  color: rgba(152, 162, 179, 0.68);
}

.brand-fact-text {
  font-size: 13.5px;
  font-weight: 500;
  color: #E4E7EC;
  line-height: 1.4;
}

/* ── 右侧表单区 ───────────────────── */
.login-form-area {
  width: 520px;
  flex-shrink: 0;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 48px 56px;
  background: #fff;
  position: relative;
}

.login-form-card {
  width: 100%;
  max-width: 364px;
}

/* 提交遮罩：01 旋转圆环 + 提示语（覆盖整个右侧表单区，避免露出半截表单） */
.login-loading {
  position: absolute;
  inset: 0;
  z-index: 6;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 14px;
  background: #fff;
}

.login-loading p {
  margin: 0;
  font-size: 13px;
  color: var(--gray-500);
  letter-spacing: 0.2px;
}

/* 遮罩已给出加载反馈，按钮内默认 spinner 不再重复 */
.login-submit-btn.is-loading :deep(.el-icon.is-loading) {
  display: none;
}

.login-form-header {
  margin-bottom: 28px;
}

.login-form-header h2 {
  font-size: 26px;
  font-weight: 700;
  color: var(--gray-900);
  margin: 0 0 8px;
  letter-spacing: -0.6px;
}

.login-form-header p {
  font-size: 13.5px;
  color: var(--gray-500);
  margin: 0;
}

.login-field {
  margin-bottom: 16px;
}

.login-label {
  display: block;
  font-size: 12.5px;
  font-weight: 600;
  color: var(--gray-700);
  margin-bottom: 7px;
}

:deep(.el-input__wrapper) {
  border-radius: 10px !important;
  padding: 0 13px !important;
  box-shadow: 0 0 0 1px var(--gray-300) inset !important;
  transition: box-shadow 0.15s ease;
}

:deep(.el-input__wrapper:hover) {
  box-shadow: 0 0 0 1px var(--gray-400) inset !important;
}

:deep(.el-input__wrapper.is-focus) {
  box-shadow: 0 0 0 1px var(--brand-500) inset, 0 0 0 3px rgba(45, 91, 227, 0.14) !important;
}

:deep(.el-input--large .el-input__wrapper) {
  min-height: 46px;
}

:deep(.el-input--large .el-input__inner) {
  font-size: 14px;
}

.login-submit-btn {
  width: 100%;
  height: 46px;
  border-radius: 10px !important;
  font-size: 15px;
  font-weight: 600;
  letter-spacing: 0.5px;
  margin-top: 10px;
  box-shadow: 0 1px 2px rgba(45, 91, 227, 0.2), 0 4px 12px rgba(45, 91, 227, 0.18) !important;
}

.login-submit-btn:hover {
  box-shadow: 0 2px 4px rgba(45, 91, 227, 0.24), 0 6px 16px rgba(45, 91, 227, 0.22) !important;
}

/* 中等屏：收一收字号与留白 */
@media (max-width: 1024px) {
  .login-brand { padding: 40px; }
  .brand-title { font-size: 30px; letter-spacing: -0.8px; }
  .login-brand-inner { gap: 40px; }
  .login-form-area { width: 440px; padding: 40px; }
}

/* 忘记密码链接 */
.login-forgot {
  margin-top: 16px;
  text-align: center;
}

.forgot-link {
  font-size: 13px;
  color: #64748b !important;
  display: inline-flex;
  align-items: center;
  gap: 4px;
}

.forgot-link:hover {
  color: var(--brand-500) !important;
}

.forgot-icon {
  font-size: 13px;
}

.login-footer {
  margin-top: 24px;
  text-align: center;
  font-size: 12px;
  color: #94a3b8;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 6px;
}

.login-footer-dot { color: #cbd5e1; }

/* ── 忘记密码弹窗内容 ───────────────── */
.forgot-dialog-body {
  padding: 8px 4px 0;
  text-align: center;
}

.forgot-dialog-icon {
  margin-bottom: 16px;
  display: flex;
  justify-content: center;
}

.forgot-dialog-tip {
  font-size: 14px;
  color: #475569;
  line-height: 1.7;
  margin-bottom: 20px;
  text-align: left;
}

/* 成功状态 */
.forgot-success-body {
  text-align: center;
  padding: 16px 4px 8px;
}

.forgot-success-icon {
  margin-bottom: 16px;
  display: flex;
  justify-content: center;
}

.forgot-success-title {
  font-size: 18px;
  font-weight: 700;
  color: #0f172a;
  margin: 0 0 12px;
}

.forgot-success-tip {
  font-size: 14px;
  color: #475569;
  line-height: 1.8;
  margin-bottom: 8px;
}

.forgot-success-username {
  display: inline-block;
  margin-top: 6px;
  font-size: 16px;
  color: var(--brand-500);
  background: #eff6ff;
  border-radius: 6px;
  padding: 2px 12px;
  letter-spacing: 1px;
}

.forgot-success-note {
  font-size: 12px;
  color: #94a3b8;
  margin: 0;
}

/* ── 移动端（必须放在最后：媒体查询不提升优先级）───────── */
@media (max-width: 768px) {
  .login-shell {
    min-height: 100dvh;
    flex-direction: column;
  }
  .login-brand { display: none; }
  /* 原来固定 480px 且 flex-shrink:0，手机上会撑出横向滚动 */
  .login-form-area {
    flex: 1 1 auto;
    width: 100%;
    min-width: 0;
    padding: 24px 20px calc(24px + env(safe-area-inset-bottom));
  }
  .login-form-card { max-width: 100%; }
  .login-form-header { margin-bottom: 24px; }
}

@media (max-width: 360px) {
  .login-form-area { padding: 20px 16px; }
}
</style>
