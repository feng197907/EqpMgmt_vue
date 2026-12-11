# DMS 系统架构文档

> 版本：v3.0 | 更新：2026-12-09 | 适用：FastAPI + Vue 3 前后端分离架构

---

## 目录

1. [架构概览](#架构概览)
2. [分层设计](#分层设计)
3. [API 模块清单](#api-模块清单)
4. [数据层](#数据层)
5. [权限系统](#权限系统)
6. [前端架构](#前端架构)
7. [关键设计决策](#关键设计决策)
8. [合规与安全机制](#合规与安全机制)

---

## 架构概览

DMS 采用 **FastAPI + Vue 3 前后端分离** 架构，后端遵循「路由 → 服务 → 模型」分层，前端使用 Vue Router + Element Plus 构建 SPA。

```
┌──────────────────────────────────────────────────────────┐
│                    浏览器（Vue 3 SPA）                      │
│  ┌────────────┐  ┌────────────┐  ┌────────────┐          │
│  │ pages/     │  │ router/    │  │ api/       │          │
│  │ 16 个页面   │  │ 路由守卫    │  │ Axios 封装 │          │
│  └─────┬──────┘  └────────────┘  └─────┬──────┘          │
│        └──────────────┬─────────────────┘                 │
│                       │ HTTP / JWT Bearer                 │
├───────────────────────┼──────────────────────────────────┤
│                       ▼                                  │
│  ┌────────────────────────────────────────────────────┐  │
│  │ FastAPI 应用（main.py）                             │  │
│  │ · lifespan：建表 / 幂等补列 / 默认账号               │  │
│  │ · 中间件：trace_id → RBAC → Audit → CORS            │  │
│  │ · 全局异常处理：500 / 422 带 trace_id               │  │
│  └───────────────────────┬────────────────────────────┘  │
│                          ▼                               │
│  ┌────────────────────────────────────────────────────┐  │
│  │ API 路由层（backend/app/api/，17 个路由模块）        │  │
│  │ 参数校验 / 权限依赖 / 响应封装                       │  │
│  └───────────────────────┬────────────────────────────┘  │
│                          ▼                               │
│  ┌────────────────────────────────────────────────────┐  │
│  │ 服务层（services/）                                  │  │
│  │ 业务规则：审批 / 签名 / 库存 / 统计 / 导出             │  │
│  └───────────────────────┬────────────────────────────┘  │
│                          ▼                               │
│  ┌────────────────────────────────────────────────────┐  │
│  │ 模型层（models/）+ Schemas（Pydantic）               │  │
│  └───────────────────────┬────────────────────────────┘  │
│                          ▼                               │
│  ┌────────────────────────────────────────────────────┐  │
│  │ SQLAlchemy 2.0 → SQLite（默认）/ MySQL（可选）       │  │
│  └────────────────────────────────────────────────────┘  │
└──────────────────────────────────────────────────────────┘
```

### 架构特点

| 特点 | 说明 |
|------|------|
| **前后端分离** | Vue 3 SPA 通过 REST API 访问后端，JWT 无状态认证 |
| **分层清晰** | Controller 不写业务逻辑，全部下沉到 `services/` |
| **双数据库** | SQLite 零配置开发；`DATABASE_URL` 切换 MySQL |
| **幂等迁移** | `create_all()` + `ensure_evolutionary_columns()` 兼容旧库；Alembic 管理版本 |
| **RBAC** | 7 种角色，middleware 粗粒度 + API 层细粒度双重校验 |
| **全链路可追溯** | trace_id 贯穿日志、审计表、前端错误上报 |

---

## 分层设计

### 层职责划分

| 层 | 目录 | 职责 |
|----|------|------|
| 路由层 | `backend/app/api/` | 参数解析、权限依赖、调用服务、响应模型 |
| 服务层 | `backend/app/services/` | 业务规则、事务编排、审计记录 |
| Schema 层 | `backend/app/schemas/` | Pydantic 请求/响应模型，自动校验 |
| 模型层 | `backend/app/models/` | SQLAlchemy ORM 表定义 |
| 中间件 | `backend/app/middleware/` | RBAC 拦截、审计日志、trace_id |
| 核心 | `backend/app/core/` | 配置、权限常量、JWT/密码哈希 |
| 数据 | `backend/app/db/` | 引擎/会话、幂等列迁移 |
| 工具 | `backend/app/utils/` | Excel 导出等公共工具 |

> ⚠️ 后端业务代码**不要**在 `api/` 层写数据库查询或业务判断，统一放 `services/`。

### 应用入口 `main.py`

```python
@asynccontextmanager
async def lifespan(app: FastAPI):
    import backend.app.models            # 注册所有表
    Base.metadata.create_all(bind=engine)
    from backend.app.db.schema import ensure_evolutionary_columns
    ensure_evolutionary_columns(engine)  # 旧库补列
    with SessionLocal() as db:
        ensure_default_accounts(db)      # 默认账号
    yield
```

中间件顺序（后添加的先执行）：`CORSMiddleware` → `AuditMiddleware` → `RBACMiddleware` → `trace_id_middleware`。CORS 放最外层，确保 401/403 也带 CORS 头。

---

## API 模块清单

| 路由模块 | 前缀 | 核心功能 |
|----------|------|----------|
| `auth` | `/api/v1/auth` | 登录、刷新令牌、当前用户、个人资料、修改密码 |
| `users` | `/api/v1/users` | 用户 CRUD |
| `devices` | `/api/v1/devices` | 设备 CRUD |
| `documents` | `/api/v1/documents` | 上传/下载/审批/版本历史 |
| `approvals` | `/api/v1/approvals` | 文档审批（密码签名） |
| `maintenance` | `/api/v1/maintenance` | 维护计划/记录/维修 |
| `maintenance_export` | `/api/v1/maintenance-export` | 维护类 Excel 导出与全局列表 |
| `spare_parts` | `/api/v1/spare-parts` | 备件 CRUD、入库/消耗、预警、成本统计、导出 |
| `borrowing` | `/api/v1/borrowing` | 借阅/归还 |
| `device_changes` | `/api/v1/device-changes` | 设备状态变更申请与审批 |
| `dashboard` | `/api/v1/dashboard` | 统计、提醒中心、到期维护 |
| `audit` | `/api/v1`（无子前缀） | 审计日志筛选/导出、系统设置、全局搜索 |
| `esign` | `/api/v1/esign` | 签名记录、锁定状态、管理员解锁 |
| `password` | `/api/v1/password` | 忘记密码与重置申请 |
| `log` | `/api/v1/log` | 前端 JS 错误上报 |
| `manual` | `/api/v1`（无子前缀） | 用户手册 HTML 渲染 |
| `work_orders` | `/api/v1/maintenance` | 检查项模板、工单状态机、逐项执行与验收 |
| `calibration` | `/api/v1/calibration` | 校准档案与记录、到期计算、档案导出 |
| `reliability` | `/api/v1`（`/reliability`） | MTBF / MTTR / 可用率 |
| `notifications` | `/api/v1`（`/notifications`） | 通知通道配置、预览、立即推送 |
| `permissions` | `/api/v1`（`/permissions`、`/roles/*`） | 权限项与角色权限矩阵 |

业务路由 **103 条路径 / 127 个操作**，完整清单见 [API_REFERENCE.md](./API_REFERENCE.md)。

### 服务层职责划分（新增模块）

| 服务 | 职责 |
|------|------|
| `work_order_service` | 工单状态流转、检查项快照、关键项判定、全量统计 |
| `calibration_service` | 档案 upsert、到期日推算、记录回写档案 |
| `reliability_service` | 停机时段聚合，计算 MTTR / MTBF / 可用率与故障分布 |
| `device_timeline_service` | 跨 7 类数据源汇总单设备事件流 |
| `kpi_service` | 仪表盘 KPI 与超期明细（两者同源，保证口径一致） |
| `notification_service` | 每日定时推送、通道适配（企微/钉钉/SMTP）、去重 |

---

## 数据层

### 数据表清单

| 表名 | 说明 |
|------|------|
| `users` | 用户账号（角色、状态、必须改密标记） |
| `devices` | 设备台账 |
| `documents` | 文档记录（含 `current_version_id`、`change_reason`） |
| `document_versions` | 文档版本不可变快照 |
| `approval_requests` / `approval_steps` | 审批流程 |
| `device_status_requests` | 设备状态变更请求 |
| `maintenance_plans` / `maintenance_records` / `device_repair_records` | 维护（维修记录含 `downtime_start/end`、`fault_category`） |
| `checklist_templates` / `checklist_items` | 检查项模板与标准步骤（可标记关键项） |
| `work_orders` / `work_order_items` | 工单与逐项执行结果（创建时快照模板项） |
| `calibration_profiles` / `calibration_records` | 校准档案（每设备一条）与历次校准记录 |
| `spare_parts` / `spare_part_inbounds` / `spare_part_consumptions` / `spare_part_alerts` | 备件 |
| `borrow_records` | 借阅记录 |
| `electronic_signatures` | 电子签名（不可删） |
| `esign_lockouts` | 签名失败锁定 |
| `role_permissions` | 角色菜单/操作权限矩阵 |
| `audit_logs` / `system_settings` | 审计与设置 |
| `password_reset_requests` | 密码重置申请 |

### SQLite / MySQL 兼容策略

- `DATABASE_URL` 未设置时使用项目根目录 `dms.db`（SQLite），零配置启动
- 设置 `mysql+pymysql://...` 切换到 MySQL，数据库需预先创建
- SQLAlchemy ORM 屏蔽大部分方言差异；`.env` 可配置连接池参数

### 幂等列迁移（重要约定）

`Base.metadata.create_all()` **只会建新表，不会给已存在的表加列**。因此项目提供 `backend/app/db/schema.py`：

```python
EVOLUTIONARY_COLUMNS = (
    ("documents", "current_version_id", "INTEGER"),
    ("documents", "change_reason", "VARCHAR(1000)"),
)
```

每次启动检查并补齐缺失列，可重复执行。新增字段时**同时**更新：

1. ORM 模型
2. Alembic 迁移脚本（`alembic/versions/`）
3. `EVOLUTIONARY_COLUMNS`（兼容不跑 Alembic 的部署方式）

---

## 权限系统

### 访问控制模型

```
User.role（7 种之一）
    │
    ├─ RBACMiddleware：路径级粗粒度拦截（如 /api/v1/users → admin）
    │
    └─ require_role(*roles) / require_admin：API 层细粒度二次校验
```

**7 种角色**：`admin`、`qa_manager`、`equipment_engineer`、`validation_engineer`、`archivist`、`production_supervisor`、`metrology_engineer`。

角色常量定义在 `core/permissions.py`；`require_role()` 工厂定义在 `api/deps.py`（因依赖 `get_current_user`，单独放避免循环导入）。

```python
# 正确
current_user: User = require_role(*APPROVER_ROLES)

# 错误！require_role() 已返回 Depends 对象
current_user: User = Depends(require_role(*APPROVER_ROLES))
```

### 审批角色

文档审批与设备变更审批统一为：`admin`、`qa_manager`、`production_supervisor`、`validation_engineer`。middleware 与 API 层映射必须保持一致，否则会出现「放行后被 API 拦死」的问题。

---

## 前端架构

| 目录 | 说明 |
|------|------|
| `src/pages/` | 21 个页面组件（Dashboard、Reminders、Devices、DeviceDetail、Documents、WorkOrders、Calibration 等） |
| `src/components/` | 复用组件（`DocPreviewDialog` 文档预览、布局、图表等） |
| `src/composables` · `src/utils/` | `useMediaQuery` 响应式断点、`deviceQr.js` 二维码与标签排版 |
| `src/router/index.js` | Vue Router 配置；除 `/login` 外均需 token，`meta.requiresAdmin` 限制管理员页 |
| `src/api/` | Axios 封装，按模块拆分 JS 文件 |
| `src/styles/theme.css` | 全局样式，含 768px 以下响应式（表格首列吸附、低频列隐藏） |

**认证流程**：登录返回 Access/Refresh Token 存 `localStorage` → Axios 请求拦截加 Bearer 头 → 401 时自动刷新令牌 → 刷新失败跳登录页。

**响应式**：`@media (max-width: 768px)` 下表格字号缩小、`.table-card` 首列 sticky、`.low-priority-col` 隐藏、筛选栏纵向排列。组件内需要按断点改变**结构**（不只是样式）时用 `useMediaQuery(query)` 取布尔值驱动 `v-if` / `:column`，例如：

- 仪表盘 KPI 在 `≤768px` 由双列改单列，`≤480px` 隐藏柱顶金额避免 6 柱重叠
- 设备详情台账描述 `:column="isNarrow ? 1 : 3"`
- 超期明细抽屉宽度 `:size="isNarrow ? '100%' : '760px'"`，表格列相应合并

---

## 关键设计决策

### 为什么选择 SPA 而非 SSR

旧版 Flask + Jinja2 SSR 在浏览器环境不可控、交互复杂时维护成本高。Vue 3 SPA 提供组件复用、响应式表单与更流畅的审批/签名交互；GMP 合规通过服务端签名验证、审计日志与权限校验保证，不依赖模板层控制。

### 为什么 JWT 双令牌

Access Token 短期有效（默认 60 分钟），Refresh Token 长期有效（默认 7 天）。降低长期令牌泄露风险，同时避免用户频繁登录。

### 为什么需要幂等列迁移

生产环境 SQLite 数据库文件由用户自行维护，不能假设每次升级都执行 Alembic。`ensure_evolutionary_columns()` 在启动时补列，保证老库直接升级可用。

### 为什么签名不可删除

21 CFR Part 11 要求电子记录不可篡改。签名记录只写不删，前端已移除删除按钮，后端没有删除端点，数据库仅保留 `is_deleted` 软删除字段用于极端场景的数据修复。

### 为什么统一 Excel 导出工具

`backend/app/utils/excel_export.py` 统一蓝底表头、冻结首行、自动筛选，避免各模块重复实现。注意参数顺序：

```python
export_to_excel_bytes(prefix, title, headers, rows, column_widths)
```

### 为什么统计数字必须同源

仪表盘曾出现「首页超期 4 项，点进去 0 条」：卡片数字来自 `kpi_service.overdue_counts()`（全库聚合），而抽屉明细是前端对已筛选、已截断的列表再 `filter`。两者数据源不同，任何筛选条件或条数上限都会让数字对不上。

现在的约定：

1. **后端出数字也出明细**——`overdue_counts()` 与 `overdue_items()` 共用同一套判定函数，接口层保证 `counts` 之和恒等于明细条数。
2. **前端不再从列表算统计**——列表页的统计卡取 `/work-orders/stats` 等专用接口，不 `filter` 当前页数据。
3. **判定口径写进同一条注释**——「已逾期 = 未结状态 且 due_date < 今天」，避免两个模块各自解释。

### 为什么工单要快照检查项

工单创建时把模板检查项复制为 `work_order_items`，而不是运行时关联模板。这样后续修改模板不会改变在途工单的判定标准——GMP 场景下，「当时按什么标准执行」必须可举证。

---

## 合规与安全机制

| 机制 | 实现 |
|------|------|
| 电子签名 | 5 类业务场景强制密码二次验证 |
| 失败锁定 | 连续 3 次密码错误锁定 5 分钟（`esign_lockouts` 表），管理员可解锁 |
| 审计追踪 | `AuditMiddleware` 自动记录请求，`log_action()` 记录关键业务操作 |
| 导出留痕 | 审计日志导出行为本身写入审计表 |
| 版本不可变 | 文档旧版本归档到 `document_versions`，可下载不可修改 |
| 日志关联 | 每个请求分配 `trace_id`，写入响应头与日志；前端 JS 错误也带 trace_id 上报 |
| 密码兼容 | bcrypt 新哈希，兼容旧版 scrypt |
| 默认账号 | 首次启动创建 admin/user，标记 `must_change_password` |

---

*本文档随架构变化更新。相关阅读：[API 参考](./API_REFERENCE.md) · [开发指南](./DEVELOPMENT.md) · [部署指南](./DEPLOYMENT.md)。*
