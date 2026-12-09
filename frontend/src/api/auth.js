import axios from 'axios'

const api = axios.create({ baseURL: import.meta.env.VITE_API_BASE || '' })

export async function login(username, password) {
  const res = await api.post('/api/v1/auth/login', { username, password })
  return res.data
}

export async function refreshToken(refresh_token) {
  const res = await api.post('/api/v1/auth/refresh', { refresh_token })
  return res.data
}

// ── 401 自动刷新（必须挂在 api 实例上） ───────────────────────────────────
// 注意：axios 的拦截器是「按实例」生效的。业务代码全部走这里创建的 api 实例，
// 如果把拦截器挂在全局 axios 上，这里返回 401 时既不会刷新令牌、也不会跳登录，
// 页面就会一直空着（访问令牌 60 分钟过期后必现）。所以刷新逻辑必须挂在本实例。

const AUTH_FREE_PATHS = ['/api/v1/auth/login', '/api/v1/auth/refresh']

// 并发的 401 只允许触发一次刷新，其余请求等同一个 Promise 的结果
let refreshing = null

function applyToken(token) {
  localStorage.setItem('access_token', token)
  api.defaults.headers.common['Authorization'] = `Bearer ${token}`
  // 保持与环境里其他 axios 默认头一致（Login.vue 也在维护这份默认值）
  axios.defaults.headers.common['Authorization'] = `Bearer ${token}`
}

function forceLogout() {
  localStorage.removeItem('access_token')
  localStorage.removeItem('refresh_token')
  delete api.defaults.headers.common['Authorization']
  delete axios.defaults.headers.common['Authorization']
  if (!window.location.pathname.startsWith('/login')) {
    window.location.replace('/login')
  }
}

async function doRefresh() {
  const rt = localStorage.getItem('refresh_token')
  if (!rt) throw new Error('no refresh token')
  const data = await refreshToken(rt)
  if (!data?.access_token) throw new Error('empty access token')
  applyToken(data.access_token)
  if (data.refresh_token) localStorage.setItem('refresh_token', data.refresh_token)
  return data.access_token
}

api.interceptors.response.use(
  (response) => response,
  async (error) => {
    const cfg = error.config || {}
    const status = error.response?.status
    const url = cfg.url || ''
    const isAuthFree = AUTH_FREE_PATHS.some((p) => url.startsWith(p))

    // 只处理「需要认证但令牌失效」的情况；登录/刷新接口的 401 原样抛给调用方
    if (status !== 401 || cfg._retry || isAuthFree) {
      return Promise.reject(error)
    }

    cfg._retry = true
    try {
      if (!refreshing) {
        refreshing = doRefresh().finally(() => {
          refreshing = null
        })
      }
      const token = await refreshing
      cfg.headers = { ...(cfg.headers || {}), Authorization: `Bearer ${token}` }
      return api(cfg)
    } catch (e) {
      forceLogout()
      return Promise.reject(error)
    }
  }
)

export default api
