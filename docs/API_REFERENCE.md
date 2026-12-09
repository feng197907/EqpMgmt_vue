# DMS API 参考文档

> 适用于当前 **FastAPI + Vue 3** 版本（文档更新：2026-12-09）。
> 除登录外所有端点均需 JWT 认证。完整交互式文档见启动后的 `/docs`（Swagger UI）与 `/redoc`。

---

## 目录

1. [认证说明](#认证说明)
2. [仪表盘与提醒中心](#仪表盘与提醒中心)
3. [设备管理](#设备管理)
4. [文档管理与版本历史](#文档管理与版本历史)
5. [审批流程与设备状态变更](#审批流程与设备状态变更)
6. [维护管理](#维护管理)
7. [备件管理与成本统计](#备件管理与成本统计)
8. [借阅管理](#借阅管理)
9. [用户管理与密码重置](#用户管理与密码重置)
10. [电子签名](#电子签名)
11. [审计日志与系统设置](#审计日志与系统设置)
12. [用户手册与前端错误上报](#用户手册与前端错误上报)
13. [数据导出](#数据导出)
14. [错误处理](#错误处理)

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
| GET | `/api/v1/devices/` | 设备列表（支持关键字、状态筛选） |
| POST | `/api/v1/devices/` | 新增设备（admin） |
| GET | `/api/v1/devices/{device_id}` | 设备详情 |
| PUT | `/api/v1/devices/{device_id}` | 编辑设备（admin） |
| DELETE | `/api/v1/devices/{device_id}` | 删除设备（admin） |

> 设备列表通过 `GET /api/v1/devices/` 的查询参数筛选；全局搜索统一走 `GET /api/v1/search?q=`。当前版本**没有**独立的设备导出端点。

**设备状态**：`active`（运行中）、`maintenance`（维护中）、`inactive`（停用）、`retired`（报废）、`debug`（调试）、`standby`（待机）、`repair`（维修）。

状态变更走审批流，见 [设备状态变更](#设备状态变更)。

---

## 文档管理与版本历史

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | `/api/v1/documents/` | 文档列表（`q`、`type` 筛选） |
| POST | `/api/v1/documents/upload` | 上传文档（multipart/form-data） |
| GET | `/api/v1/documents/{doc_id}` | 文档详情 |
| GET | `/api/v1/documents/{doc_id}/download` | 下载当前版本 |
| POST | `/api/v1/documents/{doc_id}/submit` | 提交审批 |
| DELETE | `/api/v1/documents/{doc_id}` | 删除文档（admin；仅软删） |
| GET | `/api/v1/documents/export` | 导出文档列表 xlsx |
| GET | `/api/v1/documents/{doc_id}/versions` | 版本历史列表 |
| GET | `/api/v1/documents/versions/{version_id}/download` | 下载历史版本 |

### 上传参数

```
POST /api/v1/documents/upload
Content-Type: multipart/form-data

file=@...&doc_name=IQ报告&device_id=1&doc_type=iq&version=v2.0
&change_reason=修订第3章&remarks=备注
```

上传时若同设备同类型文档已存在，旧版本会自动归档到 `document_versions` 表（不可变快照），`change_reason` 一并记录。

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

**维护类型**：`maintenance`（保养）、`calibration`（校准）、`inspection`（巡检）。

### 维护导出与全局列表（独立路由前缀）

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | `/api/v1/maintenance-export/plans?device_id=&start_date=&end_date=` | 导出计划 xlsx |
| GET | `/api/v1/maintenance-export/history?device_id=&maintenance_type=&year=` | 导出历史 xlsx |
| GET | `/api/v1/maintenance-export/history-rows?device_id=&maintenance_type=&year=` | 历史 JSON（前端表格） |
| GET | `/api/v1/maintenance-export/repairs?device_id=` | 导出维修 xlsx |
| GET | `/api/v1/maintenance-export/all-plans?device_id=` | 全局计划 JSON |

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
| `GET /api/v1/documents/export` | 文档列表 |
| `GET /api/v1/spare-parts/export` | 备件列表 |
| `GET /api/v1/maintenance-export/plans` | 维护计划 |
| `GET /api/v1/maintenance-export/history` | 维护历史 |
| `GET /api/v1/maintenance-export/repairs` | 维修记录 |
| `GET /api/v1/audit-logs/export` | 审计日志（导出留痕） |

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

*当前业务路由约 78 条（另有 `/docs`、`/redoc`、`/openapi.json` 等自动路由）。路由清单以应用运行时 `app.routes` 为准。*
