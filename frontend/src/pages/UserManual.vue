<template>
  <div>
    <div class="page-header">
      <div>
        <h2 style="margin:0;">用户手册</h2>
        <p style="margin:4px 0 0;color:#909399;">系统功能操作说明与常见问题</p>
      </div>
      <el-button @click="load" :loading="loading">
        <el-icon><Refresh /></el-icon> 刷新
      </el-button>
    </div>
    <el-card v-loading="loading">
      <div v-if="html" v-html="html" />
      <el-empty v-else description="暂无用户手册内容" />
    </el-card>
  </div>
</template>

<script>
import { ref, onMounted } from 'vue'
import { Refresh } from '@element-plus/icons-vue'
import api from '../api/auth'

export default {
  name: 'UserManualPage',
  components: { Refresh },
  setup() {
    const html = ref('')
    const loading = ref(false)

    const load = async () => {
      loading.value = true
      try {
        const res = await api.get('/api/v1/user-manual', { responseType: 'text' })
        html.value = typeof res.data === 'string' ? res.data : ''
      } catch (e) {
        html.value = ''
      } finally {
        loading.value = false
      }
    }

    onMounted(load)
    return { html, loading, load }
  },
}
</script>

<style scoped>
.page-header { display:flex; justify-content:space-between; align-items:center; margin-bottom:16px; }
</style>
