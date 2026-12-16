# DMS API 参考文档

> 适用于当前 **FastAPI + Vue 3** 版本（文档更新：2026-12-16）。
> 除登录外所有端点均需 JWT 认证。完整交互式文档见启动后的 `/docs`（Swagger UI）与 `/redoc`。

---

## 目录

1. [认证说明](#认证说明)
2. [仪表盘与提醒中心](#仪表盘与提醒中心)
3. [设备管理](#设备管理)
4. [设备时间线与可靠性](#设备时间线与可靠性)
5. [文档管理与版本历史](#文档管理与版本历史)
6. [审批流程与设备状态变更](#审批流程与设备状态变更)
7. [维护管理](#维护管理)
8. [维护工单](#维护工单)
9. [计量校准](#计量校准)
10. [备件管理与成本统计](#备件管理与成本统计)
11. [借阅管理](#借阅管理)
12. [用户管理与密码重置](#用户管理与密码重置)
13. [电子签名](#电子签名)
14. [审计日志与系统设置](#审计日志与系统设置)
15. [主动通知](#主动通知)
16. [权限与菜单](#权限与菜单)
17. [用户手册与前端错误上报](#用户手册与前端错误上报)
18. [数据导出](#数据导出)
19. [错误处理](#错误处理)

---

## 认证说明

- **认证方式**：JWT Bearer Token（Access + Refresh 双令牌）
- **请求头**：`Authorization: Bearer <access_token>`
- **登录端点**：`POST /api/v1/auth/login`（无需认证 ✅）
- **默认账号**：`admin / admin123`（管理员）、`user / user123`（设备工程师）；首次登录强制修改密码
- **未认证响应**：`401 {"detail": "..."}`；权限不足：`403`
- **权限控制**：`middleware/rbac.py` 做路径级粗粒度拦截；API 层用 `require_role(*roles)` / `require_admin` 做二次校验

```bash
# 登录
curl -X POST http://localhost:8000/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{"username":"admin","password":"admin123"}'

# 响应
{
  "access_token": "eyJhbGciOi...",
  "refresh_token": "eyJhbGciOi...",
  "token_type": "bearer",
  "must_change_password": false
}
```

> ⚠️ `require_role()` 返回的是 FastAPI `Depends` 对象，正确写法是
> `current_user: User = require_role(*ROLES)`，**不要**再包一层 `Depends()`。

---

## 仪表盘与提醒中心

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | `/api/v1/dashboard/stats` | 统计概览（设备/维护/审批/借阅/备件） |
| GET | `/api/v1/dashboard/due-maintenance` | 到期维护明细 |
| GET | `/api/v1/dashboard/reminders?days=30` | 提醒中心聚合数据 |
| GET | `/api/v1/dashboard/kpi?days=90` | 质量效率 KPI：校准合格率、维护按时率、超期计数、备件成本趋势 |
| GET | `/api/v1/dashboard/overdue-items?limit=200` | 超期事项明细（与 KPI 的超期计数同源） |

### 质量效率 KPI

```
GET /api/v1/dashboard/kpi?days=90
```

```json
{
  "generated_at": "2026-12-11T19:53:44",
  "calibration": {"total": 9, "passed": 9, "failed": 0, "rate": 100.0, "window_days": 365},
  "maintenance": {"total": 3, "with_due": 3, "on_time": 1, "rate": 33.33, "window_days": 365},
  "overdue": {"work_orders": 2, "maintenance_plans": 3, "calibrations": 2, "total": 7},
  "spare_cost": {
    "months": 6,
    "trend": [{"month": "2026-07", "label": "7月", "amount": 3440.0, "quantity": 4, "ratio": 100.0}],
    "total": 6333.0, "peak": 3440.0
  }
}
```

`overdue` 三项之和即 `total`，抽屉列表的条数与 `total` 恒等。

### 超期事项明细

```
GET /api/v1/dashboard/overdue-items?limit=200
```

```json
{
  "total": 7,
  "counts": {"work_orders": 2, "maintenance_plans": 3, "calibrations": 2},
  "returned": 7,
  "items": [
    {"type": "maintenance_plan", "type_label": "维护计划", "ref_id": 1,
     "device_id": 2, "device_code": "DEMO-HPLC-001", "device_name": "高效液相色谱仪",
     "title": "校准计划（每 365 天）", "due_date": "2026-11-29", "overdue_days": 12}
  ]
}
```

`type` 取值 `work_order` / `maintenance_plan` / `calibration`；`ref_id` 用于跳转到对应记录；按 `overdue_days` 倒序。

### 提醒中心

```
GET /api/v1/dashboard/reminders?days=30
```

**权限**：所有已登录用户。**响应结构**：

```json
{
  "calibration": [{"source":"document","id":1,"device_code":"EQ-001","device_name":"反应釜",
                   "title":"校准证书","due_date":"2026-12-15","days_left":6,
                   "severity":"warning","label":"7日内到期"}],
  "maintenance": [{"id":2,"device_code":"EQ-002","maintenance_type":"maintenance",
                   "due_date":"2026-12-07","days_left":-2,"severity":"danger","label":"已逾期"}],
  "approvals": [{"id":3,"doc_name":"URS","created_by":"user","created_at":"..."}],
  "borrowed": [{"id":4,"doc_name":"IQ报告","borrower":"张三","expected_return_date":"2026-12-01",
                "severity":"danger"}],
  "spare_alerts": [{"id":5,"spare_part_id":2,"alert_type":"low_stock","message":"库存不足"}],
  "device_changes": [{"id":6,"device_id":1,"new_status":"retired","reason":"设备报废"}],
  "summary": {"calibration_count":1,"maintenance_count":1,"approvals_count":1,
              "borrowed_count":1,"spare_alerts_count":1,"device_changes_count":1,"total":6}
}
```

`severity` 取值：`danger`（逾期）、`warning`（今日/7 日内）、`info`（需关注）。顶部铃铛与侧栏菜单徽章使用 `summary.total`。

---

## 设备管理

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | `/api/v1/devices/` | 设备列表（`show_inactive`、`keyword`、可选分页） |
| POST | `/api/v1/devices/` | 新增设备（admin） |
| GET | `/api/v1/devices/{device_id}` | 设备详情 |
| PUT | `/api/v1/devices/{device_id}` | 编辑设备（admin） |
| DELETE | `/api/v1/devices/{device_id}` | 删除设备（admin） |
| GET | `/api/v1/devices/export` | 导出设备台账 xlsx（`show_inactive`、`keyword`） |
| GET | `/api/v1/devices/import-template` | 下载导入模板 xlsx（无需认证） |
| POST | `/api/v1/devices/import?mode=upsert` | 批量导入（admin，multipart），`mode` = `upsert` / `skip` |
| GET | `/api/v1/devices/{device_id}/timeline` | 设备时间线（见下节） |

### 列表分页约定

设备与文档列表共用同一套约定：

```bash
GET /api/v1/devices/?page=1&page_size=20&keyword=色谱&show_inactive=false
```

- **不传 `page`** → 返回数组，兼容旧调用（下拉框、关联选择等内部用途）
- **传 `page`** → 返回分页对象

```json
{"items": [...], "total": 12, "page": 1, "page_size": 20}
```

`page_size` 默认 20、上限 200。

### 批量导入

```
POST /api/v1/devices/import?mode=upsert
Content-Type: multipart/form-data

file=@设备台账.xlsx
```

```json
{
  "created": 8, "updated": 2, "skipped": 1, "total_errors": 1,
  "errors": [{"row": 7, "message": "设备编码重复：HPLC-001"}]
}
```

设备编码为必填且唯一；`mode=upsert` 覆盖同编码设备，`mode=skip` 跳过。`errors` 最多返回 20 条，`row` 为 Excel 行号。

**设备状态**：`active`（运行中）、`maintenance`（维护中）、`inactive`（停用）、`retired`（报废）、`debug`（调试）、`standby`（待机）、`repair`（维修）。

状态变更走审批流，见 [设备状态变更](#设备状态变更)。全局搜索统一走 `GET /api/v1/search?q=`。

---

## 设备时间线与可靠性

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | `/api/v1/devices/{device_id}/timeline?limit=200&types=document,work_order` | 单设备事件流 |
| GET | `/api/v1/reliability?days=90` | 全设备可靠性概览 |
| GET | `/api/v1/reliability/{device_id}?days=90` | 单设备 MTBF / MTTR / 可用率 |

> 维护管理页底部的可靠性卡片固定调用 `GET /api/v1/reliability/{device_id}`，只显示当前选中设备的指标；切换页面顶部设备后重新查询。时间字段统一为 UTC，前端用 `formatUtcTime` 转成本地时间显示。

### 设备时间线

`types` 为逗号分隔的事件类型，省略则全部返回：

| 类型 | 来源 |
|------|------|
| `document` | 文档上传 / 复核 |
| `maintenance` | 维护记录 |
| `repair` | 维修记录 |
| `calibration` | 校准记录 |
| `work_order` | 工单状态变化 |
| `status_change` | 设备状态变更请求与审批 |
| `signature` | 电子签名 |

```json
{
  "device_id": 2,
  "items": [
    {"type": "work_order", "time": "2026-12-11T09:30:00", "title": "液相色谱仪校准前检查",
     "status": "pending", "detail": "待开始 · 截止 2026-12-09", "ref_id": 2}
  ]
}
```

按时间倒序，`limit` 上限 500。

### 可靠性指标

```
GET /api/v1/reliability/10?days=90
```

```json
{
  "device_id": 10,
  "window_days": 90,
  "failures": 1,
  "downtime_hours": 6.0,
  "mttr_hours": 6.0,
  "mtbf_hours": 4314.0,
  "availability": 99.86,
  "by_category": [{"category": "设备故障", "count": 1, "downtime_hours": 6.0}]
}
```

计算基于维修记录的 `downtime_start` / `downtime_end`：`MTTR = 停机总时长 ÷ 故障次数`，`MTBF = (窗口时长 − 停机时长) ÷ 故障次数`，`availability = 1 − 停机时长 ÷ 窗口时长`。窗口可选 30 / 90 / 180 / 365 天。

---

## 文档管理与版本历史

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | `/api/v1/documents/` | 文档列表（`q`、`device_id`、`doc_type`、`uploader`、可选分页） |
| POST | `/api/v1/documents/upload` | 上传文档（multipart/form-data） |
| GET | `/api/v1/documents/{doc_id}` | 文档详情 |
| GET | `/api/v1/documents/{doc_id}/download` | 下载当前版本（计下载次数） |
| GET | `/api/v1/documents/{doc_id}/preview` | 在线预览（PDF / 图片 / 纯文本 / Word，`inline` 返回） |
| GET | `/api/v1/documents/download-zip` | 批量打包下载 |
| POST | `/api/v1/documents/{doc_id}/submit` | 提交审批 |
| POST | `/api/v1/documents/{doc_id}/review` | 记录一次复审并滚动下次复审日 |
| DELETE | `/api/v1/documents/{doc_id}` | 删除文档（仅 admin；软删除，不限制文档状态） |
| GET | `/api/v1/documents/export` | 导出文档列表 xlsx |
| GET | `/api/v1/documents/{doc_id}/versions` | 版本历史列表 |
| GET | `/api/v1/documents/versions/{version_id}/download` | 下载历史版本 |

### 在线预览

```
GET /api/v1/documents/12/preview
```

- PDF → `application/pdf`，响应头 `Content-Disposition: inline`，前端用 `<iframe>` 内嵌
- 图片（png/jpg/jpeg/gif/webp/bmp/svg）→ 对应 `image/*`
- 纯文本（txt/csv/md/log）→ `text/plain; charset=utf-8`；前端按 UTF-8 解码出现乱码时自动按 GBK 重试
- Word `.docx` → 用标准库提取正文段落与表格文本，写入临时文本文件以 `text/plain; charset=utf-8` 内联返回（不保留排版，零新依赖）
- 老式 Word `.doc` → 服务器安装 LibreOffice（`soffice`）时转 PDF 返回 `application/pdf`；未安装或转换失败 → `400 {"detail": "旧版 .doc 需要服务器安装 LibreOffice 才能在线预览，请下载后查看"}`
- 其他格式 → `400 {"detail": "该格式暂不支持在线预览，请下载后查看"}`

预览**不累加** `download_count`，但会写一条 `preview_document` 审计日志。转换生成的临时文件在响应发送后由后台任务清理。前端预览请求使用 `responseType: 'blob'`，遇到 4xx 时会解析错误 blob 中的 `detail` 并展示真实原因（不再统一显示「预览失败」）。

### 文档复审

```bash
POST /api/v1/documents/12/review
{"cycle_days": 365, "remark": "内容核对无误，继续有效"}
```

`cycle_days` 为 `0` 表示不纳入定期复审（`next_review_date` 置空）。否则 `next_review_date = 今天 + cycle_days`，同时写入 `last_review_at` / `last_review_by`。进入 30 天窗口的文档出现在提醒中心「待复审」。

### 上传参数

```
POST /api/v1/documents/upload
Content-Type: multipart/form-data

file=@...&doc_name=IQ报告&device_id=1&doc_type=iq&version=v2.0
&change_reason=修订第3章&remarks=备注
```

上传时**仅当文件名与同设备、同类型下已有文档同名**，才视为该文档的新版本：旧版本自动归档到 `document_versions` 表（不可变快照），`change_reason` 一并记录；不同名称的同类型文档互不影响，可同时生效。

### 版本历史响应示例

```json
[
  {"id": 12, "document_id": 3, "version": "v1.0", "doc_name": "IQ报告",
   "file_path": "uploads/xxx.pdf", "uploaded_by": "admin",
   "upload_time": "2026-11-01T10:20:00", "change_reason": "首次上传", "is_current": false}
]
```

> 路由顺序：`/export`、`/versions/{id}/download` 等静态路径必须定义在 `/{doc_id}` 之前。

---

## 审批流程与设备状态变更

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | `/api/v1/approvals/` | 审批任务列表 |
| GET | `/api/v1/approvals/pending` | 待审批列表 |
| POST | `/api/v1/approvals/{request_id}/approve` | 通过（需电子签名密码） |
| POST | `/api/v1/approvals/{request_id}/reject` | 驳回（需电子签名密码） |
| GET | `/api/v1/device-changes/` | 设备状态变更请求列表 |
| POST | `/api/v1/device-changes/` | 提交状态变更申请 |
| POST | `/api/v1/device-changes/{request_id}/decide` | 审批变更（admin / qa_manager），body 需 `action`、`password`（电子签名二次验证）、`comment` |

`DeviceStatusRequest` 响应含 `current_status`（变更前状态）与 `new_status`（目标状态），用于 GMP 追溯。

### 审批决策（重要变更）

审批**必须先通过电子签名密码验证，再生效**（不是事后补签）：

```bash
curl -X POST http://localhost:8000/api/v1/approvals/5/approve \
  -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \
  -d '{"comment":"同意","password":"当前用户密码"}'
```

**审批角色**：`admin`、`qa_manager`、`production_supervisor`、`validation_engineer`（middleware 与 API 层已统一）。

**设备变更决策**：

```bash
POST /api/v1/device-changes/7/decide
{"action":"approve","comment":"确认报废","password":"当前用户密码"}
```

**文档审批归档范围**：审批通过时只归档「同一 `device_id` + 同一 `doc_type` + 同一 `doc_name`」下其他 `active` 文档，同设备同类型但不同名称的文档不会被归档（修复旧版按 `device_id + doc_type` 全量归档的问题）。后端启动时会执行幂等的 `repair_misarchived_documents()`：若某文档名称下已没有任何 `active/pending/draft` 文档，则将最新一条被误归档的文档恢复为 `active`。

**删除文档**：`DELETE /api/v1/documents/{doc_id}` 仅 `admin` 可调用（`require_admin`），其他角色返回 `403 需要管理员权限`；不限制文档状态（生效/归档/待审批/草稿均可软删除）。

---

## 维护管理

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | `/api/v1/maintenance/devices/{device_id}/plans` | 维护计划列表 |
| POST | `/api/v1/maintenance/devices/{device_id}/plans` | 创建计划（admin） |
| PUT | `/api/v1/maintenance/devices/{device_id}/plans/{plan_id}` | 编辑计划（admin） |
| DELETE | `/api/v1/maintenance/devices/{device_id}/plans/{plan_id}` | 删除计划（admin） |
| POST | `/api/v1/maintenance/devices/{device_id}/plans/{plan_id}/close` | 关闭计划（admin） |
| GET | `/api/v1/maintenance/devices/{device_id}/plans/{plan_id}/records` | 维护记录列表 |
| POST | `/api/v1/maintenance/devices/{device_id}/plans/{plan_id}/records` | 新增维护记录（admin） |
| GET | `/api/v1/maintenance/devices/{device_id}/repair-records` | 维修记录列表 |
| POST | `/api/v1/maintenance/devices/{device_id}/repair-records` | 新增维修记录（admin） |
| DELETE | `/api/v1/maintenance/devices/{device_id}/repair-records/{record_id}` | 删除维修记录（admin） |

**维护类型**：`preventive`（预防性维护）、`calibration`（校准）、`inspection`（定期检查）。

> **故障维修计划已移除**：`POST/PUT` 计划接口拒绝 `maintenance_type="corrective"`（返回 400），创建计划下拉也不再提供该类型。历史遗留的 `corrective` 计划保留在数据库中可查看/停用，但不再进入提醒中心、每日推送、仪表盘 KPI 与超期明细；维修记录 `result="fixed"` 也不会再自动推进任何计划的下次到期日。故障与停机统一记录在维修记录中，可靠性指标仍由维修记录的停机时段计算。

**维修记录的停机字段**：新增/编辑维修记录时可传 `downtime_start`、`downtime_end`、`fault_category`、`production_line`。停机时段是 [`/reliability`](#设备时间线与可靠性) 计算 MTBF / MTTR / 可用率的唯一依据；不填则该条记录不参与停机统计。

| 字段 | 类型 | 说明 |
|------|------|------|
| `downtime_start` | datetime | 停机开始 |
| `downtime_end` | datetime \| null | 停机结束；为空时按当前时间计算 |
| `fault_category` | string \| null | 故障类别：机械 / 电气 / 控制系统 / 软件 / 其他 等 |
| `production_line` | string \| null | 受影响生产线 |

**页面口径**：维护管理页的可靠性卡片调用 `GET /api/v1/reliability/{device_id}?days=180`，只统计当前选中设备（切换设备即重新查询）；接口返回时间字段为 UTC，前端通过 `utils/datetime.js` 的 `formatUtcTime` 转为浏览器本地时间展示。

### 维护导出与全局列表（独立路由前缀）

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | `/api/v1/maintenance-export/plans?device_id=&start_date=&end_date=` | 导出计划 xlsx |
| GET | `/api/v1/maintenance-export/history?device_id=&maintenance_type=&year=` | 导出历史 xlsx |
| GET | `/api/v1/maintenance-export/history-rows?device_id=&maintenance_type=&year=` | 历史 JSON（前端表格） |
| GET | `/api/v1/maintenance-export/repairs?device_id=` | 导出维修 xlsx |
| GET | `/api/v1/maintenance-export/all-plans?device_id=` | 全局计划 JSON |

---

## 维护工单

前缀 `/api/v1/maintenance`（与维护模块共用前缀，路由段为 `/work-orders`）。

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | `/api/v1/maintenance/templates` | 检查项模板列表（含检查项） |
| POST | `/api/v1/maintenance/templates` | 新建模板 |
| GET | `/api/v1/maintenance/work-orders` | 工单列表（`status`、`device_id`、`assignee`、`include_closed`、`overdue`、`limit`） |
| GET | `/api/v1/maintenance/work-orders/stats` | 全量统计（不受列表筛选影响） |
| POST | `/api/v1/maintenance/work-orders` | 创建工单 |
| GET | `/api/v1/maintenance/work-orders/{id}` | 工单详情（含检查项与逐项结果） |
| POST | `/api/v1/maintenance/work-orders/{id}/start` | 开始执行 |
| POST | `/api/v1/maintenance/work-orders/{id}/execute` | 录入检查项结果 |
| POST | `/api/v1/maintenance/work-orders/{id}/submit` | 提交验收 |
| POST | `/api/v1/maintenance/work-orders/{id}/accept` | 验收通过 |
| POST | `/api/v1/maintenance/work-orders/{id}/cancel?reason=` | 取消 |

### 状态机

```
pending → in_progress → pending_accept → completed
   │            │              │
   └────────────┴──────────────┴──→ cancelled
```

「已逾期」不是状态，而是 `status ∈ (pending, in_progress, pending_accept)` 且 `due_date < 今天` 的组合判定。

### 统计

```
GET /api/v1/maintenance/work-orders/stats
```

```json
{"pending": 2, "in_progress": 2, "pending_accept": 1,
 "completed": 3, "cancelled": 1, "overdue": 2, "total": 9, "open": 5,
 "as_of": "2026-12-11"}
```

### 创建工单

```bash
POST /api/v1/maintenance/work-orders
{
  "device_id": 5,
  "title": "灭菌器月度预防性维护",
  "template_id": 1,
  "plan_id": 3,
  "assignee": "张工",
  "priority": "high",
  "due_date": "2026-12-20",
  "remark": "季度保养，含安全阀检查"
}
```

`template_id` 省略时默认套用预防性维护检查表；工单创建时会把模板检查项复制成 `work_order_items` 快照，后续改模板不影响在途工单。

**关联维护计划（`plan_id`，可选）**：
- 计划必须存在、属于同一 `device_id`、且 `is_active=True` 且 `is_closed=False`，否则返回 `400`（`维护计划不存在` / `维护计划不属于该设备` / `维护计划已停用或已关闭，不能关联新工单`）。
- 传入 `plan_id` 且未传 `due_date` 时，`due_date` 自动取该计划的 `next_due_date`。
- 列表/详情响应包含 `plan_id` 与 `plan_label`（形如 `#3 预防性维护（2027-01-15 到期）`；无关联则为 `null`）。
- 验收通过且 `result="合格"` 时，关联计划的 `next_due_date` 自动滚动为 `今天 + interval_days`；结果不合格不滚动。

**前端行为**：新建工单选择设备后，「关联维护计划」下拉只列出该设备启用中的计划（显示 `#ID 维护类型 · 下次到期`）；选中计划会自动把计划到期日填入截止日期，仍可手动修改；切换设备会清空旧计划与自动填入的日期。

### 录入执行结果

```bash
POST /api/v1/maintenance/work-orders/5/execute
{
  "items": [
    {"item_id": 21, "result": "pass"},
    {"item_id": 22, "result": "fail", "remark": "门密封圈有轻微裂纹，已申请备件"}
  ],
  "remark": "整体完成，2 项待复检"
}
```

`result` 取 `pass` / `fail` / `na`。**判定为 `fail` 时必须写 `remark`**，否则返回 `400`。关键项（`is_critical`）出现 `fail` 时工单结果自动判「不合格」。

### 提交验收与验收

```bash
POST /api/v1/maintenance/work-orders/5/submit   # 检查项未填完 → 400，提示剩余项数
POST /api/v1/maintenance/work-orders/5/accept   # 验收通过，写入 accepted_by / accepted_at / result
```

---

## 计量校准

前缀 `/api/v1/calibration`。

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | `/api/v1/calibration/profiles` | 校准档案列表（`q`、`due_days`） |
| GET | `/api/v1/calibration/profiles/export` | 导出校准档案 xlsx |
| GET | `/api/v1/calibration/devices/without-profile` | 尚未建档的设备 |
| GET | `/api/v1/calibration/records` | 全局校准记录（`device_id`、`limit`） |
| GET | `/api/v1/calibration/devices/{device_id}/profile` | 单设备档案；未建档返回 `null` |
| PUT | `/api/v1/calibration/devices/{device_id}/profile` | 创建或更新档案 |
| GET | `/api/v1/calibration/devices/{device_id}/records` | 单设备校准记录 |
| POST | `/api/v1/calibration/devices/{device_id}/records` | 新增校准记录并回写档案 |

> 路由顺序：`/devices/without-profile` 必须定义在 `/devices/{device_id}` 之前。

### 档案字段

```bash
PUT /api/v1/calibration/devices/2/profile
{
  "range_min": "0.1", "range_max": "10.0", "unit": "mL/min",
  "tolerance": "±2%", "uncertainty": "0.8%",
  "standard_asset_no": "STD-FLOW-2201", "standard_valid_until": "2027-03-31",
  "cycle_days": 180,
  "remark": "按年度校准计划执行"
}
```

`next_due_date` 由「上次校准日期 + 周期」自动推算，不需要手工传。

### 新增校准记录

```bash
POST /api/v1/calibration/devices/2/records
{
  "calibrated_at": "2026-06-19",
  "calibration_type": "外校",
  "result": "合格",
  "certificate_no": "CAL-2026-0619",
  "valid_until": "2026-12-15",
  "calibrated_by": "省计量院",
  "standard_asset_no": "STD-FLOW-2201",
  "standard_valid_until": "2027-03-31",
  "error_deviation": "0.6%"
}
```

`result` 取 `合格` / `限用` / `不合格`；`calibration_type` 取 `内校` / `外校`。保存后自动回写档案的 `last_calibrated_at`、`next_due_date`、`result`、`certificate_no`。

校准记录是仪表盘「校准合格率」的统计来源（合格条数 ÷ 窗口内总条数）。

---

## 备件管理与成本统计

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | `/api/v1/spare-parts/` | 备件列表（`q`、`category`、`stock` 筛选） |
| POST | `/api/v1/spare-parts/` | 新增备件 |
| GET | `/api/v1/spare-parts/{part_id}` | 备件详情 |
| PUT | `/api/v1/spare-parts/{part_id}` | 编辑备件 |
| DELETE | `/api/v1/spare-parts/{part_id}` | 删除备件 |
| GET | `/api/v1/spare-parts/active-list` | 启用备件下拉 |
| POST | `/api/v1/spare-parts/{part_id}/inbound` | 入库 |
| POST | `/api/v1/spare-parts/{part_id}/consumption` | 消耗 |
| GET | `/api/v1/spare-parts/{part_id}/inbounds` | 入库记录 |
| GET | `/api/v1/spare-parts/{part_id}/consumptions` | 消耗记录 |
| GET | `/api/v1/spare-parts/{part_id}/alerts` | 该备件预警 |
| GET | `/api/v1/spare-parts/alerts-list/unresolved-count` | 未处理预警数 |
| POST | `/api/v1/spare-parts/alerts/{alert_id}/resolve` | 处理预警 |
| GET | `/api/v1/spare-parts/stats` | 成本统计 |
| POST | `/api/v1/spare-parts/batch-consume` | 批量消耗 |
| GET | `/api/v1/spare-parts/export` | 导出 xlsx |

### 成本统计

```
GET /api/v1/spare-parts/stats?start_date=2026-01-01&end_date=2026-12-31&part_id=3
```

```json
{
  "total_cost": 1250.5,
  "record_count": 18,
  "by_part": [
    {"spare_part_id": 3, "part_name": "O型密封圈", "quantity": 25, "cost": 312.5}
  ]
}
```

### 批量消耗

```bash
POST /api/v1/spare-parts/batch-consume
{"items":[{"spare_part_id":1,"quantity":2},{"spare_part_id":3,"quantity":1}],
 "remark":"季度保养消耗"}
```

> 入库后自动更新 `current_stock` 与加权平均价；消耗后自动触发预警检查。

---

## 借阅管理

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | `/api/v1/borrowing/` | 借阅列表 |
| POST | `/api/v1/borrowing/` | 借阅文档 |
| GET | `/api/v1/borrowing/my` | 我的借阅 |
| POST | `/api/v1/borrowing/{record_id}/return` | 归还文档 |
| DELETE | `/api/v1/borrowing/{record_id}` | 删除借阅记录 |

借阅功能可通过系统设置 `borrowing_enabled` 开关关闭。

---

## 用户管理与密码重置

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | `/api/v1/users/` | 用户列表（admin） |
| POST | `/api/v1/users/` | 创建用户（admin） |
| GET | `/api/v1/users/{user_id}` | 用户详情（admin） |
| PUT | `/api/v1/users/{user_id}` | 编辑用户（admin） |
| DELETE | `/api/v1/users/{user_id}` | 删除用户（admin） |
| GET | `/api/v1/auth/me` | 当前用户信息 |
| PUT | `/api/v1/auth/profile` | 修改个人资料 |
| PUT | `/api/v1/auth/change-password` | 修改密码 |
| POST | `/api/v1/auth/refresh` | 刷新令牌 |
| POST | `/api/v1/password/request-reset` | 提交重置申请（无需登录 ✅） |
| GET | `/api/v1/password/resets` | 重置申请列表 |
| GET | `/api/v1/password/resets/count` | 待处理数 |
| POST | `/api/v1/password/resets/{request_id}/reset` | 执行重置 |
| POST | `/api/v1/password/resets/{request_id}/cancel` | 取消申请 |

---

## 电子签名

符合 21 CFR Part 11 的签名机制：**密码二次验证 + 失败锁定 + 签名不可删除**。

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | `/api/v1/esign/` | 签名记录列表（支持 `record_type`、`record_id`、`sign_meaning` 筛选） |
| POST | `/api/v1/esign/` | 手工创建签名（需密码） |
| GET | `/api/v1/esign/lockout-status` | 查询当前用户锁定状态 |
| POST | `/api/v1/esign/unlock` | 管理员解锁 |

### 创建签名

```bash
POST /api/v1/esign/
{
  "record_type": "approval",
  "record_id": 1,
  "sign_meaning": "approved",
  "sign_meaning_label": "审批通过",
  "password": "当前用户密码",
  "remark": "可选备注"
}
```

**签名含义（sign_meaning）**：`approved`（审批通过）、`rejected`（驳回）、`executed`（执行确认）、`reviewed`（QA 审核）、`changed`（变更确认）。

### 失败锁定

- 密码错误累计 **3 次** → 账户锁定 **5 分钟**，期间返回 `429`
- 锁定状态查询：`GET /api/v1/esign/lockout-status`
  ```json
  {"failed_attempts": 3, "locked_until": "2026-12-09T17:10:00", "is_locked": true}
  ```
- 管理员解锁（需管理员自身密码）：
  ```bash
  POST /api/v1/esign/unlock
  {"username":"admin","admin_password":"管理员密码"}
  ```
- 签名记录**没有删除接口**；数据库层面仅支持软删除标记（`is_deleted`），前端无删除入口。

---

## 审计日志与系统设置

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | `/api/v1/audit-logs` | 日志列表（分页 + 多维筛选） |
| GET | `/api/v1/audit-logs/target-types` | 目标类型下拉数据 |
| GET | `/api/v1/audit-logs/export` | 导出日志 xlsx（导出行为留痕） |
| GET | `/api/v1/settings` | 系统设置列表 |
| PUT | `/api/v1/settings/{setting_key}` | 更新设置项 |
| GET | `/api/v1/search?q=` | 全局搜索（设备/文档/备件） |

### 审计日志筛选

```
GET /api/v1/audit-logs?user=admin&action=upload&target_type=document
  &start_date=2026-12-01&end_date=2026-12-31&page=1&page_size=50
```

响应字段含 `id`、`user`、`action`、`target_type`、`target_id`、`details`、`before_value`、`after_value`、`reason`、`ip_address`、`log_time`。

**系统设置项**：

| 键 | 说明 | 类型 |
|----|------|------|
| `borrowing_enabled` | 借阅功能开关 | 布尔 |
| `approval_enabled` | 审批流程开关 | 布尔 |
| `auto_approve_document` | 文档自动生效 | 布尔 |
| `doc_auto_active` | 文档审批后自动生效 | 布尔 |

---

## 主动通知

前缀 `/api/v1/notifications`。所有端点仅管理员可调用（预览除外）。

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | `/api/v1/notifications/config` | 读取通道配置（Webhook 与 SMTP 密码脱敏） |
| PUT | `/api/v1/notifications/config` | 更新配置（忽略 `***` / `******` 占位值） |
| GET | `/api/v1/notifications/preview` | 生成当前待办推送内容（不发送） |
| POST | `/api/v1/notifications/send` | 立即推送一次（强制发送，忽略「无待办跳过」） |

### 配置项

| 键 | 类型 | 说明 |
|----|------|------|
| `notify_enabled` | `"true"` / `"false"` | 每日推送总开关 |
| `notify_daily_time` | `"08:30"` | 推送时间（`HH:MM`，24 小时制） |
| `notify_wecom_webhook` | url | 企业微信群机器人地址 |
| `notify_dingtalk_webhook` | url | 钉钉群机器人地址（含 `access_token` 与 `sign`） |
| `notify_email_to` | string | 收件人，多人逗号分隔 |
| `smtp_host` / `smtp_port` / `smtp_user` / `smtp_password` / `smtp_from` | string | SMTP 参数 |
| `smtp_ssl` | `"true"` / `"false"` | `true` 走 SSL(465)，`false` 走 STARTTLS(587) |
| `notify_last_sent_at` | datetime | 上次成功推送时间，由系统写入 |

### 预览与推送

```bash
GET /api/v1/notifications/preview

{
  "text": "【设备管理日报】2026-12-11\n\n已逾期 7 项：...\n7 日内到期 3 项：...",
  "html": "<div>...</div>",
  "counts": {"overdue": 7, "due_7": 3, "approvals": 3, "overdue_orders": 2, "borrow_overdue": 1, "spare_alerts": 3},
  "channels": ["wecom"]
}
```

```bash
POST /api/v1/notifications/send

{"results": {"wecom": {"ok": true, "message": "ok"}, "email": {"ok": false, "message": "SMTP 认证失败"}}}
```

推送内容与提醒中心同源：30 天内到期的维护 / 校准 / 文档复审（按逾期、今日、7 日内、30 日内分桶）、待审批、逾期工单、借阅超期、备件预警。无待办时定时任务自动跳过；`send` 为强制发送，用于连通性验证。

---

## 权限与菜单

前缀 `/api/v1`。

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | `/api/v1/permissions` | 全部权限项定义 |
| GET | `/api/v1/roles/permissions` | 所有角色的权限矩阵 |
| GET | `/api/v1/roles/{role}/permissions` | 单角色权限 |
| PUT | `/api/v1/roles/{role}/permissions` | 更新单角色权限（admin） |

登录后前端依据该接口返回的菜单权限渲染侧边栏；切换账号后权限立即生效，无需重新登录。

---

## 用户手册与前端错误上报

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | `/api/v1/user-manual` | 渲染 `docs/使用手册.md` 为 HTML（需登录） |
| POST | `/api/v1/log/js-error` | 前端 JS 错误上报（204，无需等待响应） |

用户手册按文件 mtime 缓存：修改 `docs/使用手册.md` 后，下一次请求即生效，无需重启或重新构建前端。若缺少 `markdown` 依赖，页面会显示"渲染失败"提示。

---

## 数据导出

统一使用 `openpyxl` 生成 `.xlsx`，蓝底表头、冻结首行、自动筛选。

| 导出端点 | 说明 |
|----------|------|
| `GET /api/v1/devices/export` | 设备台账 |
| `GET /api/v1/documents/export` | 文档列表 |
| `GET /api/v1/spare-parts/export` | 备件列表 |
| `GET /api/v1/calibration/profiles/export` | 校准档案 |
| `GET /api/v1/maintenance-export/plans` | 维护计划 |
| `GET /api/v1/maintenance-export/history` | 维护历史 |
| `GET /api/v1/maintenance-export/repairs` | 维修记录 |
| `GET /api/v1/audit-logs/export` | 审计日志（导出行为本身留痕） |

统一参数：筛选条件与列表接口一致；响应头 `Content-Disposition: attachment; filename="<module>_YYYYMMDD_HHMMSS.xlsx"`。设备、文档、校准、审计的导出会额外写一条 `export_*` 审计日志。

前端下载统一用 Axios `responseType: 'blob'` + `URL.createObjectURL`。

---

## 错误处理

| 状态码 | 说明 |
|--------|------|
| 200 | 成功 |
| 201 / 204 | 创建成功 / 无内容（JS 错误上报） |
| 400 | 请求参数错误 |
| 401 | 未认证或令牌过期 |
| 403 | 角色权限不足 |
| 404 | 资源不存在 |
| 422 | Pydantic 请求体验证失败 |
| 429 | 电子签名密码失败过多，账户锁定 |
| 500 | 服务器内部错误 |

**5xx 与 422 响应含 `trace_id`**，与 `logs/app.log`、`logs/error.log` 中的记录对应，便于定位。

```json
{"detail":"Internal Server Error","error":"...","trace_id":"a1b2c3d4e5f6"}
```

| 常见错误 | 原因 | 处理 |
|----------|------|------|
| `账号已锁定` | 签名密码连续错 3 次 | 等 5 分钟或管理员解锁 |
| `库存不足` | 消耗量超过当前库存 | 先入库 |
| `no such column` | 旧库缺新增列 | 启动时 `ensure_evolutionary_columns` 自动补列；确认已重启服务 |

---

*当前业务路由 **103 条路径 / 127 个操作**（另有 `/docs`、`/redoc`、`/openapi.json` 等自动路由）。路由清单以应用运行时 `app.routes` 或 `/openapi.json` 为准。*
