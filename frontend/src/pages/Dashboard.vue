<template>
  <div class="dashboard">
    <!-- 页面头 -->
    <div class="page-header">
      <div class="page-header-left">
        <h1 class="page-title">仪表盘</h1>
        <p class="page-subtitle">欢迎回来，<strong>{{ username }}</strong> · 以下是系统今日概况</p>
      </div>
      <div class="page-header-right">
        <span class="dashboard-time">
          <el-icon><Clock /></el-icon>
          {{ currentTime }}
        </span>
      </div>
    </div>

    <!-- 统计指标 -->
    <div class="stat-grid">
      <div
        v-for="s in statCards"
        :key="s.key"
        class="stat-card"
        :class="[`stat-card--${s.tone}`, { 'is-zero': !s.value }]"
        role="button"
        tabindex="0"
        @click="$router.push(s.path)"
        @keydown.enter="$router.push(s.path)"
      >
        <div class="stat-card__head">
          <span class="stat-card__label">{{ s.label }}</span>
          <div class="stat-card__icon">
            <el-icon><component :is="s.icon" /></el-icon>
          </div>
        </div>
        <div class="stat-card__value">{{ s.value }}</div>
        <div class="stat-card__foot">
          <span>{{ s.foot }}</span>
          <el-icon><ArrowRight /></el-icon>
        </div>
      </div>
    </div>

    <!-- KPI：校准合格率 / 维护按时完成率 / 超期数 / 备件成本趋势（P2-4） -->
    <section class="panel kpi-panel">
      <header class="panel__head">
        <h2 class="panel__title">质量与效率指标</h2>
        <span class="panel__hint">近 12 个月口径 · 备件成本为近 6 个月</span>
      </header>
      <div class="kpi-body">
        <div class="kpi-grid">
          <div class="kpi-tile">
            <span class="kpi-label">校准合格率</span>
            <span class="kpi-value" :class="rateClass(kpi.calibration?.rate)">
              {{ fmtRate(kpi.calibration?.rate) }}
            </span>
            <span class="kpi-foot">
              合格 {{ kpi.calibration?.passed ?? 0 }} / 共 {{ kpi.calibration?.total ?? 0 }} 份记录
            </span>
          </div>
          <div class="kpi-tile">
            <span class="kpi-label">维护按时完成率</span>
            <span class="kpi-value" :class="rateClass(kpi.maintenance?.rate)">
              {{ fmtRate(kpi.maintenance?.rate) }}
            </span>
            <span class="kpi-foot">
              按时 {{ kpi.maintenance?.on_time ?? 0 }} / 有截止 {{ kpi.maintenance?.with_due ?? 0 }} 单
            </span>
          </div>
          <div class="kpi-tile" role="button" tabindex="0" @click="$router.push('/work-orders')">
            <span class="kpi-label">超期事项</span>
            <span class="kpi-value" :class="{ 'kpi-value--danger': kpi.overdue?.total }">
              {{ kpi.overdue?.total ?? 0 }}
            </span>
            <span class="kpi-foot">
              工单 {{ kpi.overdue?.work_orders ?? 0 }} · 维护计划 {{ kpi.overdue?.maintenance_plans ?? 0 }}
              · 校准 {{ kpi.overdue?.calibrations ?? 0 }}
            </span>
          </div>
          <div class="kpi-tile">
            <span class="kpi-label">备件成本（近 6 个月）</span>
            <span class="kpi-value">¥ {{ fmtMoney(kpi.spare_cost?.total) }}</span>
            <span class="kpi-foot">月均 ¥ {{ fmtMoney((kpi.spare_cost?.total || 0) / (kpi.spare_cost?.months || 6)) }}</span>
          </div>
        </div>

        <div class="kpi-chart">
          <div class="kpi-chart__head">
            <span>备件成本趋势</span>
            <span class="kpi-chart__peak">峰值 ¥ {{ fmtMoney(kpi.spare_cost?.peak) }}</span>
          </div>
          <div class="kpi-bars">
            <div v-for="item in kpi.spare_cost?.trend || []" :key="item.month" class="kpi-bar-col">
              <span class="kpi-bar-value">¥{{ fmtMoney(item.amount) }}</span>
              <div class="kpi-bar-track">
                <div class="kpi-bar" :style="{ height: Math.max(item.ratio, item.amount ? 4 : 0) + '%' }" />
              </div>
              <span class="kpi-bar-label">{{ item.label }}</span>
            </div>
          </div>
        </div>
      </div>
    </section>

    <!-- 快捷操作 + 系统状态 -->
    <div class="dash-grid">
      <section class="panel">
        <header class="panel__head">
          <h2 class="panel__title">快捷操作</h2>
          <span class="panel__hint">常用功能入口</span>
        </header>
        <div class="action-grid">
          <button
            v-for="a in quickActions"
            :key="a.path"
            type="button"
            class="action-item"
            @click="$router.push(a.path)"
          >
            <span class="action-item__icon" :class="`action-item__icon--${a.tone}`">
              <el-icon><component :is="a.icon" /></el-icon>
            </span>
            <span class="action-item__text">
              <span class="action-item__title">{{ a.label }}</span>
              <span class="action-item__desc">{{ a.desc }}</span>
            </span>
            <el-icon class="action-item__arrow"><ArrowRight /></el-icon>
          </button>
        </div>
      </section>

      <section class="panel">
        <header class="panel__head">
          <h2 class="panel__title">系统状态</h2>
          <span class="panel__hint">实时</span>
        </header>

        <div class="status-list">
          <div v-for="s in systemStatus" :key="s.name" class="status-row">
            <span class="status-row__name">{{ s.name }}</span>
            <span class="status-badge" :class="`status-badge--${s.level}`">{{ s.label }}</span>
          </div>
        </div>

        <div class="status-meta">
          <div class="status-meta__row">
            <span>系统版本</span>
            <b>v2.0</b>
          </div>
          <div class="status-meta__row">
            <span>当前账号</span>
            <b>{{ username }}<template v-if="role"> · {{ role }}</template></b>
          </div>
        </div>
      </section>
    </div>
  </div>
</template>

<script>
import { ref, computed, onMounted, onUnmounted } from 'vue'
import {
  Monitor, Document, Check, Box, Tools, Reading,
  User, List, Upload, Clock, ArrowRight
} from '@element-plus/icons-vue'
import { listDevices } from '../api/devices'
import { listDocuments } from '../api/documents'
import api from '../api/auth'
import { hasPerm } from '../utils/permissions'

export default {
  name: 'DashboardPage',
  components: {
    Monitor, Document, Check, Box, Tools, Reading,
    User, List, Upload, Clock, ArrowRight
  },
  setup() {
    const deviceCount = ref(0)
    const docCount = ref(0)
    const pendingCount = ref(0)
    const lowStockCount = ref(0)
    const username = ref('用户')
    const role = ref('')
    const currentTime = ref('')
    let timer = null

    const updateTime = () => {
      const now = new Date()
      currentTime.value = now.toLocaleString('zh-CN', {
        month: '2-digit', day: '2-digit',
        hour: '2-digit', minute: '2-digit',
      })
    }
    updateTime()
    timer = setInterval(updateTime, 30000)

    // 概览卡片同样按权限过滤：设备工程师不应看到“待审批”这类无权模块入口
    const statCards = computed(() => [
      {
        key: 'devices', label: '活跃设备', value: deviceCount.value,
        icon: Monitor, tone: 'blue', path: '/devices', foot: '设备台账', perm: 'devices',
      },
      {
        key: 'docs', label: '文档总数', value: docCount.value,
        icon: Document, tone: 'teal', path: '/documents', foot: '文档库', perm: 'documents',
      },
      {
        key: 'approvals', label: '待审批', value: pendingCount.value,
        icon: Check, tone: 'amber', path: '/approvals', foot: '待办任务', perm: 'approvals',
      },
      {
        key: 'stock', label: '库存预警', value: lowStockCount.value,
        icon: Box, tone: 'red', path: '/spare-parts', foot: '低于安全库存', perm: 'spare_parts',
      },
    ].filter((c) => hasPerm(c.perm)))

    // 快捷入口按当前账号权限过滤：无权限的模块不展示，避免点进去被拦截
    const quickActions = computed(() => [
      { path: '/devices', label: '设备管理', desc: '登记与查询资产', icon: Monitor, tone: 'blue', perm: 'devices' },
      { path: '/documents/upload', label: '上传文档', desc: '提交待审文件', icon: Upload, tone: 'violet', perm: 'doc_upload' },
      { path: '/approvals', label: '审批任务', desc: '处理待办事项', icon: Check, tone: 'amber', perm: 'approvals' },
      { path: '/maintenance', label: '维护管理', desc: '保养与校准计划', icon: Tools, tone: 'teal', perm: 'maintenance' },
      { path: '/spare-parts', label: '备件管理', desc: '入库与领用', icon: Box, tone: 'red', perm: 'spare_parts' },
      { path: '/borrowing', label: '借阅管理', desc: '借出与归还', icon: Reading, tone: 'teal', perm: 'borrowing' },
      { path: '/users', label: '用户管理', desc: '账号与角色权限', icon: User, tone: 'blue', perm: 'users' },
      { path: '/audit-logs', label: '审计日志', desc: '操作留痕追溯', icon: List, tone: 'violet', perm: 'audit_logs' },
    ].filter((a) => hasPerm(a.perm)))

    // ── KPI（P2-4） ────────────────────────────────────────
    const kpi = ref({})
    const fmtRate = (v) => (v == null ? '—' : `${Number(v).toFixed(1)}%`)
    const fmtMoney = (v) => Number(v || 0).toLocaleString('zh-CN', {
      minimumFractionDigits: 0, maximumFractionDigits: 0,
    })
    const rateClass = (v) => {
      if (v == null) return ''
      if (v < 90) return 'kpi-value--danger'
      if (v < 97) return 'kpi-value--warning'
      return 'kpi-value--ok'
    }
    const loadKpi = async () => {
      try {
        const res = await api.get('/api/v1/dashboard/kpi', { params: { days: 365, months: 6 } })
        kpi.value = res.data || {}
      } catch (e) {
        kpi.value = {}
      }
    }

    const systemStatus = ref([
      { name: '设备管理模块', level: 'active', label: '正常' },
      { name: '文档审批流程', level: 'active', label: '正常' },
      { name: '备件库存监控', level: 'active', label: '正常' },
      { name: '数据备份服务', level: 'active', label: '正常' },
    ])

    onMounted(async () => {
      try {
        const res = await api.get('/api/v1/auth/me')
        username.value = res.data?.username || '用户'
        role.value = res.data?.role || ''
      } catch (e) { /* ignore */ }

      try {
        const devices = await listDevices()
        deviceCount.value = devices.length
      } catch (e) { /* ignore */ }

      try {
        const docs = await listDocuments()
        docCount.value = docs.length
      } catch (e) { /* ignore */ }

      try {
        const approvals = await api.get('/api/v1/approvals/')
        pendingCount.value = (approvals.data || []).length
      } catch (e) { /* ignore */ }

      loadKpi()

      try {
        const parts = await api.get('/api/v1/spare-parts/')
        lowStockCount.value = (parts.data || []).filter(
          p => (p.quantity || 0) < (p.min_quantity || 5)
        ).length
      } catch (e) { /* ignore */ }
    })

    onUnmounted(() => {
      if (timer) clearInterval(timer)
    })

    return {
      deviceCount, docCount, pendingCount, lowStockCount,
      username, role, currentTime, statCards, quickActions, systemStatus,
      kpi, fmtRate, fmtMoney, rateClass,
    }
  },
}
</script>

<style scoped>
.dashboard-time {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  font-size: 12.5px;
  font-weight: 500;
  color: var(--text-muted);
  font-variant-numeric: tabular-nums;
}
.dashboard-time .el-icon { font-size: 14px; color: var(--gray-400); }

/* 零值态：没有数据时不占用语义色，整页更安静 */
.stat-card.is-zero::before { background: var(--gray-300); }
.stat-card.is-zero .stat-card__icon {
  background: var(--gray-100);
  color: var(--gray-400);
}
.stat-card.is-zero .stat-card__value { color: var(--gray-400); }

/* ── 统计卡栅格 ──────────────────────────────── */
.stat-grid {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 16px;
}

/* ── KPI 面板（P2-4） ─────────────────────────── */
.kpi-panel { margin-top: 16px; }
.kpi-body {
  display: grid;
  grid-template-columns: minmax(0, 1.15fr) minmax(0, 1fr);
  gap: 18px;
  padding: 16px 20px 20px;
}
.kpi-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 12px;
}
.kpi-tile {
  display: flex;
  flex-direction: column;
  gap: 4px;
  padding: 12px 14px;
  border: 1px solid var(--border-subtle);
  border-radius: var(--radius-md);
  background: var(--gray-25, #FAFAFB);
  cursor: default;
}
.kpi-tile[role="button"] { cursor: pointer; }
.kpi-tile[role="button"]:hover { border-color: var(--brand-300, #BFD3FF); }
.kpi-label { font-size: 12px; color: var(--text-muted); }
.kpi-value {
  font-size: 24px;
  font-weight: 700;
  color: var(--text-strong);
  font-variant-numeric: tabular-nums;
  letter-spacing: -0.3px;
}
.kpi-value--ok { color: #067647; }
.kpi-value--warning { color: #B54708; }
.kpi-value--danger { color: #B42318; }
.kpi-foot { font-size: 11.5px; color: var(--text-faint); line-height: 1.5; }

.kpi-chart {
  display: flex;
  flex-direction: column;
  border: 1px solid var(--border-subtle);
  border-radius: var(--radius-md);
  padding: 12px 14px;
}
.kpi-chart__head {
  display: flex;
  align-items: baseline;
  justify-content: space-between;
  font-size: 12.5px;
  color: var(--text-muted);
  margin-bottom: 10px;
}
.kpi-chart__peak { font-size: 11.5px; color: var(--text-faint); }
.kpi-bars {
  display: flex;
  align-items: flex-end;
  gap: 10px;
  flex: 1;
  min-height: 120px;
}
.kpi-bar-col {
  flex: 1;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 4px;
  min-width: 0;
}
.kpi-bar-value { font-size: 10.5px; color: var(--text-faint); font-variant-numeric: tabular-nums; }
.kpi-bar-track {
  width: 100%;
  height: 100px;
  display: flex;
  align-items: flex-end;
  background: var(--gray-50, #F9FAFB);
  border-radius: 4px;
  overflow: hidden;
}
.kpi-bar {
  width: 100%;
  background: linear-gradient(180deg, #3B82F6 0%, #2563EB 100%);
  border-radius: 4px 4px 0 0;
  transition: height 0.3s ease;
}
.kpi-bar-label { font-size: 11px; color: var(--text-muted); }

/* ── 面板 ─────────────────────────────────────── */
.dash-grid {
  display: grid;
  grid-template-columns: minmax(0, 1.65fr) minmax(0, 1fr);
  gap: 16px;
  margin-top: 16px;
  align-items: stretch;
}

.panel {
  display: flex;
  flex-direction: column;
  background: var(--surface-card);
  border: 1px solid var(--border-subtle);
  border-radius: var(--radius-lg);
  box-shadow: var(--shadow-sm);
  overflow: hidden;
}

.panel__head {
  display: flex;
  align-items: baseline;
  justify-content: space-between;
  gap: 12px;
  padding: 16px 20px 14px;
  border-bottom: 1px solid var(--border-subtle);
}

.panel__title {
  margin: 0;
  font-size: 14.5px;
  font-weight: 600;
  color: var(--text-strong);
  letter-spacing: -0.1px;
}

.panel__hint {
  font-size: 12px;
  color: var(--text-faint);
}

/* ── 快捷操作 ─────────────────────────────────── */
.action-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 8px;
  padding: 12px;
}

.action-item {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 12px 12px;
  border: 1px solid transparent;
  border-radius: var(--radius-md);
  background: transparent;
  cursor: pointer;
  text-align: left;
  font-family: inherit;
  transition: background 0.16s ease, border-color 0.16s ease;
  min-width: 0;
}

.action-item:hover {
  background: var(--gray-25);
  border-color: var(--border-subtle);
}

.action-item:focus-visible {
  outline: 2px solid var(--brand-500);
  outline-offset: 1px;
}

.action-item__icon {
  width: 36px;
  height: 36px;
  border-radius: var(--radius-sm);
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 17px;
  flex-shrink: 0;
}

.action-item__icon {
  background: var(--gray-100);
  color: var(--gray-600);
  transition: background 0.16s ease, color 0.16s ease;
}

.action-item:hover .action-item__icon--blue   { background: var(--brand-50);  color: var(--brand-500); }
.action-item:hover .action-item__icon--teal   { background: var(--green-50);  color: var(--green-500); }
.action-item:hover .action-item__icon--amber  { background: var(--amber-50);  color: var(--amber-500); }
.action-item:hover .action-item__icon--red    { background: var(--red-50);    color: var(--red-500); }
.action-item:hover .action-item__icon--violet { background: var(--violet-50); color: var(--violet-500); }

.action-item__text {
  display: flex;
  flex-direction: column;
  gap: 2px;
  min-width: 0;
  flex: 1;
}

.action-item__title {
  font-size: 13.5px;
  font-weight: 600;
  color: var(--text-strong);
  line-height: 1.35;
}

.action-item__desc {
  font-size: 12px;
  color: var(--text-muted);
  line-height: 1.35;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.action-item__arrow {
  font-size: 13px;
  color: var(--gray-300);
  flex-shrink: 0;
  opacity: 0;
  transform: translateX(-3px);
  transition: opacity 0.16s ease, transform 0.16s ease;
}

.action-item:hover .action-item__arrow {
  opacity: 1;
  transform: translateX(0);
  color: var(--gray-400);
}

/* ── 系统状态 ─────────────────────────────────── */
.status-row .status-badge {
  background: transparent;
  padding: 0;
  font-size: 12.5px;
  font-weight: 500;
}

.status-list {
  display: flex;
  flex-direction: column;
  padding: 6px 12px;
  flex: 1 1 auto;
}

.status-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  padding: 11px 8px;
  border-bottom: 1px solid #F4F5F7;
}

.status-row:last-child { border-bottom: none; }

.status-row__name {
  font-size: 13px;
  font-weight: 500;
  color: var(--text-body);
}

.status-meta {
  padding: 12px 20px 16px;
  border-top: 1px solid var(--border-subtle);
  background: #FCFCFD;
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.status-meta__row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  font-size: 12px;
  color: var(--text-muted);
}

.status-meta__row b {
  font-weight: 600;
  color: var(--gray-700);
  font-variant-numeric: tabular-nums;
  text-align: right;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

/* ── 响应式 ───────────────────────────────────── */
@media (max-width: 1200px) {
  .stat-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); }
  .dash-grid { grid-template-columns: minmax(0, 1fr); }
}

@media (max-width: 768px) {
  /* 时间不必独占一行，和标题挤在一处更紧凑 */
  .page-header .page-header-right { width: auto; }
  .dashboard-time { font-size: 12px; }
  .stat-grid { gap: 10px; }
  .dash-grid { gap: 12px; margin-top: 12px; }
  .panel__head { padding: 13px 14px 11px; }
  .action-grid { grid-template-columns: minmax(0, 1fr); padding: 8px; gap: 2px; }
  .action-item { padding: 10px; }
  .action-item__arrow { display: none; }
  .status-list { padding: 4px 8px; }
  .status-row { padding: 10px 6px; }
  .status-meta { padding: 12px 14px 14px; }

  /* KPI：窄屏改为「指标 2×2 + 趋势图整行」，避免图表被挤成一列细柱 */
  .kpi-body {
    grid-template-columns: minmax(0, 1fr);
    gap: 12px;
    padding: 12px 14px 14px;
  }
  .kpi-grid { gap: 10px; }
  .kpi-tile { padding: 10px 12px; }
  .kpi-label { font-size: 11.5px; }
  .kpi-value { font-size: 20px; }
  /* 金额较长时不再换行（¥ 与数字断成两行） */
  .kpi-value { white-space: nowrap; }
  .kpi-chart { padding: 10px 12px 12px; }
  .kpi-chart__head { font-size: 12px; margin-bottom: 8px; }
  .kpi-bar-track { height: 88px; }
  .kpi-bars { gap: 6px; min-height: 88px; }
  .kpi-bar-label { font-size: 10.5px; white-space: nowrap; }
}

/* 窄手机（≤480px）：6 根柱挤在一起，柱顶金额会互相压叠，改用标题栏的峰值 */
@media (max-width: 480px) {
  .kpi-bar-value { display: none; }
  .kpi-bars { gap: 4px; }
}
</style>
