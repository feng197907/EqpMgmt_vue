import { onUnmounted, ref } from 'vue'

/**
 * 响应式媒体查询：随视口宽度变化自动更新，用于按断点切换布局密度
 * （如 el-descriptions 的列数、表格是否精简列）。
 * 监听器在组件卸载时移除，避免多个详情页反复进出时泄漏。
 */
export function useMediaQuery(query) {
  const supported = typeof window !== 'undefined' && typeof window.matchMedia === 'function'
  const matches = ref(supported ? window.matchMedia(query).matches : false)
  if (!supported) return matches

  const mql = window.matchMedia(query)
  const handler = (event) => {
    matches.value = event.matches
  }
  // 老版 Safari 只支持 addListener
  if (mql.addEventListener) mql.addEventListener('change', handler)
  else mql.addListener(handler)

  onUnmounted(() => {
    if (mql.removeEventListener) mql.removeEventListener('change', handler)
    else mql.removeListener(handler)
  })

  return matches
}
