import { createApp } from 'vue'
import App from './App.vue'
import router from './router'
import ElementPlus from 'element-plus'
import zhCn from 'element-plus/es/locale/lang/zh-cn'
import 'element-plus/dist/index.css'
import './styles/theme.css'
import './styles/loading.css'
import axios from 'axios'
import api from './api/auth'
import { reportJsError } from './api/log'

// ── Global JS Error Capture ────────────────────────────────────────────────

// Layer 1: synchronous script errors (window.onerror)
window.onerror = function (message, source, lineno, colno, error) {
  reportJsError({
    message: String(message),
    source,
    lineno,
    colno,
    stack: error?.stack,
    type: 'onerror',
  })
  return false // don't suppress default browser console output
}

// Layer 2: unhandled Promise rejections
window.addEventListener('unhandledrejection', (event) => {
  const reason = event.reason
  reportJsError({
    message: reason?.message || String(reason) || 'Unhandled Promise rejection',
    source: null,
    lineno: null,
    colno: null,
    stack: reason?.stack || null,
    type: 'unhandledrejection',
  })
})

// ── Base URL & Auth Token ─────────────────────────────────────────────────
// In dev mode baseURL is empty so requests go through Vite proxy.
axios.defaults.baseURL = import.meta.env.VITE_API_BASE || ''
api.defaults.baseURL = import.meta.env.VITE_API_BASE || ''
const token = localStorage.getItem('access_token')
if (token) {
	axios.defaults.headers.common['Authorization'] = `Bearer ${token}`
	api.defaults.headers.common['Authorization'] = `Bearer ${token}`
}

// ── 401 自动刷新 ───────────────────────────────────────────────────────────
// 刷新与跳登录的逻辑写在 ./api/auth.js 里，挂在业务实际使用的 api 实例上。
// 不要在这里挂 axios 全局拦截器：拦截器按实例生效，挂错实例会导致令牌过期后
// 页面静默变空（既不刷新也不跳登录）。

// ── Vue App ────────────────────────────────────────────────────────────────
const app = createApp(App)

// Layer 3: Vue component errors (renders, watchers, lifecycle hooks)
app.config.errorHandler = (err, instance, info) => {
  reportJsError({
    message: err?.message || String(err),
    source: info || null,
    lineno: null,
    colno: null,
    stack: err?.stack || null,
    type: 'vue_errorHandler',
  })
  // Re-throw so the browser console still shows the error
  console.error('[Vue Error]', err, info)
}

app.use(router)
// 中文语言包：全局生效，覆盖日期选择器面板（月份/星期/今天/此刻按钮）、
// 分页（共 N 条 / 条每页 / 前往）、表格空数据、下拉无匹配等组件内置文案。
// 不配则 Element Plus 默认走英文。
app.use(ElementPlus, { locale: zhCn })
app.mount('#app')
