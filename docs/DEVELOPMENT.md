# DMS 开发指南

> 面向开发者：环境搭建、项目结构、添加新功能、运行测试。适用于 **FastAPI + Vue 3** 架构。

---

## 目录

1. [环境搭建](#环境搭建)
2. [项目结构详解](#项目结构详解)
3. [开发工作流](#开发工作流)
4. [添加新功能](#添加新功能)
5. [数据库操作规范](#数据库操作规范)
6. [前端开发规范](#前端开发规范)
7. [测试指南](#测试指南)
8. [日志与调试](#日志与调试)
9. [常见问题](#常见问题)

---

## 环境搭建

### 前置要求

- Python 3.12+（本机使用 `py -3` 启动）
- Node.js 16+ / npm
- Git
- （可选）MySQL 8.0+，默认使用 SQLite 无需安装
- （可选）LibreOffice（`soffice`）：仅老式 `.doc` 在线预览需要；不安装时 `.doc` 会提示下载查看，`.docx` 使用 Python 标准库提取文本，无需额外依赖

### 快速启动

```bash
# 1. 创建虚拟环境（Windows）
python -m venv .venv
.venv\Scripts\activate

# 2. 安装后端依赖（从项目根目录执行）
pip install -r backend/requirements.txt

# 3. 启动后端（终端 1）
uvicorn backend.app.main:app --host 0.0.0.0 --port 8000 --reload

# 4. 启动前端（终端 2）
cd frontend
npm install
npm run dev
```

访问 `http://localhost:5173`，使用 `admin / admin123` 登录。Windows 用户也可直接运行 `start.bat` 一键启动。

### 依赖清单

见 `backend/requirements.txt`。关键依赖：

| 依赖 | 用途 |
|------|------|
| `fastapi` / `uvicorn[standard]` | Web 框架与 ASGI 服务器 |
| `sqlalchemy` / `alembic` | ORM 与数据库迁移 |
| `python-jose` / `passlib[bcrypt]` / `werkzeug` | JWT 与密码哈希 |
| `pydantic` | 请求/响应校验 |
| `pymysql` | MySQL 驱动 |
| `python-multipart` | 文件上传 |
| `python-dotenv` | 环境变量 |
| `openpyxl` | Excel 导出 |
| `markdown` | 用户手册渲染（缺失时手册页显示渲染失败提示） |

---

## 项目结构详解

```
EqpMgmt_vue-main/
├── backend/app/
│   ├── main.py              # 应用入口：路由注册、中间件、lifespan
│   ├── api/                 # 路由层（23 个模块）
│   │   ├── auth.py users.py devices.py documents.py
│   │   ├── approvals.py device_changes.py maintenance.py work_orders.py
│   │   ├── calibration.py reliability.py notifications.py permissions.py
│   │   ├── maintenance_export.py spare_parts.py borrowing.py
│   │   ├── esign.py dashboard.py audit.py password.py
│   │   ├── log.py manual.py deps.py
│   ├── services/            # 业务逻辑层
│   │   ├── auth_service.py user_service.py device_service.py
│   │   ├── document_service.py approval_service.py
│   │   ├── maintenance_service.py work_order_service.py
│   │   ├── calibration_service.py reliability_service.py
│   │   ├── device_timeline_service.py kpi_service.py
│   │   ├── notification_service.py permission_service.py
│   │   ├── spare_part_service.py esign_service.py dashboard_service.py
│   │   ├── audit_service.py settings_service.py search_service.py
│   │   └── bootstrap_service.py
│   ├── schemas/             # Pydantic 请求/响应模型
│   ├── models/              # SQLAlchemy ORM 模型
│   │   ├── esign.py         # ElectronicSignature + ESignLockout
│   │   ├── document.py      # Document + DocumentVersion
│   │   ├── work_order.py    # 检查项模板 + 工单 + 工单检查项
│   │   ├── calibration.py   # 校准档案 + 校准记录
│   │   ├── role_permission.py # 角色权限矩阵
│   │   └── ...
│   ├── middleware/          # rbac.py 权限拦截、audit.py 审计记录
│   ├── core/                # config.py、permissions.py、security.py
│   ├── db/                  # session.py 引擎/会话、schema.py 幂等补列
│   └── utils/               # excel_export.py 统一 Excel 导出
├── alembic.ini              # Alembic CLI 配置（sqlalchemy.url 为占位，env.py 运行时覆盖）
├── alembic/versions/        # 迁移脚本（001 初始、002 签名合规、003 变更原状态）
├── frontend/src/
│   ├── api/                 # Axios 封装（按模块）
│   ├── pages/               # 16 个页面组件
│   ├── router/index.js      # 路由与守卫
│   └── styles/theme.css     # 全局样式与响应式
├── docs/                    # 文档
├── backend/tests/           # pytest 测试
├── dms.db                   # 默认 SQLite 数据库
└── .env.example             # 环境变量示例
```

---

## 开发工作流

```
1. 拉取最新代码：git pull origin main
2. 安装/更新依赖：pip install -r backend/requirements.txt
3. 启动后端：uvicorn backend.app.main:app --port 8000 --reload
4. 启动前端：cd frontend && npm run dev
5. 修改代码 → 运行测试 → git commit → git push
```

**提交规范**（Conventional Commits）：

```
feat: 新增提醒中心页面
fix: 修复审计导出参数顺序错误
docs: 更新 API 参考文档
test: 添加电子签名锁定测试
```

---

## 添加新功能

### 后端：新增一个 API 模块

**步骤 1**：创建 `backend/app/schemas/your_module.py`

```python
from pydantic import BaseModel

class ItemOut(BaseModel):
    id: int
    name: str
    model_config = ConfigDict(from_attributes=True)
```

**步骤 2**：创建 `backend/app/services/your_module.py`，写业务逻辑（不要放在 API 层）

**步骤 3**：创建 `backend/app/api/your_module.py`

```python
from fastapi import APIRouter, Depends
router = APIRouter()

@router.get("/", response_model=List[ItemOut])
def list_items(db: Session = Depends(get_db),
               current_user: User = get_current_user):
    return your_service.list_items(db)
```

**步骤 4**：在 `backend/app/main.py` 注册路由

```python
from backend.app.api import your_module as your_router
app.include_router(your_router.router, prefix="/api/v1/your-module", tags=["your_module"])
```

**步骤 5**：如需新的路径权限，在 `backend/app/middleware/rbac.py` 的映射中补充

### 前端：接入新功能

1. 在 `frontend/src/api/` 创建对应的 JS 封装（Axios 实例来自 `api/auth.js`）
2. 在 `frontend/src/pages/` 创建 Vue 组件
3. 在 `frontend/src/router/index.js` 添加路由
4. 在 `frontend/src/pages/Layout.vue` 添加菜单项与 `PAGE_NAMES` 映射

### 添加新数据表 / 字段

1. 在 `backend/app/models/` 定义 ORM 模型
2. 在 `backend/app/models/__init__.py` 导入（否则 `create_all()` 不会建表）
3. 编写 Alembic 迁移：`py -3 -m alembic revision -m "add xxx"`（依赖根目录 `alembic.ini`；真实 URL 由 `alembic/env.py` 从 `settings` 注入，不要在 ini 里写生产凭据）
4. **如果是给已有表加列**，必须同步更新 `backend/app/db/schema.py` 的 `EVOLUTIONARY_COLUMNS`——本项目实际靠 `create_all()` 建表，它不会给已存在的表加列，启动时的幂等补列才是老库升级的关键路径

> 新增带唯一约束的字段（如 `device_code`）时，服务层需先做重复预检再落库，否则会抛 `IntegrityError` 变成 500。

---

## 数据库操作规范

### 获取会话

```python
from backend.app.db.session import SessionLocal

with SessionLocal() as db:
    items = db.query(Item).all()
```

API 层通过 `db: Session = Depends(get_db)` 注入，不要自己创建会话。

### 权限依赖

```python
from backend.app.api.deps import require_role, require_admin
from backend.app.core.permissions import ROLE_QA

# require_role() 已返回 Depends 对象，直接赋值
current_user: User = require_role(*ROLE_QA)
current_user: User = require_admin
```

> ⚠️ 不要再包一层 `Depends(require_role(...))`，会导致 "not callable" 错误。

### 系统设置读写

```python
from backend.app.services.settings_service import get_setting_value, set_setting

enabled = get_setting_value(db, "borrowing_enabled", default="true")
set_setting(db, "borrowing_enabled", "false", current_user=current_user)
```

### 事务

```python
try:
    db.add(item)
    db.commit()
except Exception:
    db.rollback()
    raise
```

---

## 前端开发规范

### 组件与样式

- 优先使用 Element Plus 组件（`el-table`、`el-dialog`、`el-form`）
- 全局样式写入 `frontend/src/styles/theme.css`；页面专属样式放 `<style scoped>`
- 响应式：768px 以下表格首列吸附（`.table-card`）、低频列隐藏（`.low-priority-col`）
- API 调用统一放 `src/api/*.js`，不要在组件里直接写 `fetch`
- 时间显示：后端时间以 UTC 存储且无时区标识，前端统一用 `src/utils/datetime.js` 的 `formatUtcTime()` 转成本地时区展示；日期计算用本地日期（不要用 `toISOString()` 取日期，避免跨日差一天）
- 权限展示：按钮/菜单显隐用 `src/utils/permissions.js` 的 `hasPerm` / `currentRole`；仅管理员操作的按钮（例如文档删除）用 `currentRole() === 'admin'` 控制，同时后端仍需二次校验
- 字段中文化：接口仍返回英文枚举/字段，展示统一使用 `src/utils/fieldLabels.js` 映射（与后端 `backend/app/utils/field_labels.py` 保持一致）

### 认证与路由

- 除 `/login` 外所有路由需要 token；管理员页加 `meta: { requiresAdmin: true }`
- 令牌存 `localStorage` 的 `access_token` / `refresh_token`
- 401 由 Axios 拦截器处理自动刷新

### 用户手册

`docs/使用手册.md` 由后端 `/api/v1/user-manual` 渲染，按 mtime 缓存。修改 Markdown 后下一次打开手册页即生效，无需重启后端或重新构建前端。

---

## 测试指南

### 运行测试

```bash
# 从项目根目录运行（本机 Python 3.12）
py -3 -m pytest backend/tests/ -q

# 运行特定测试
py -3 -m pytest backend/tests/test_esign.py -q
```

### 当前基线

截至 2026-12-16：**156 passed / 0 failed**。覆盖认证、设备、校准、工单、可靠性、通知、权限、分页、导出、KPI、时间线、预览、超期口径、维护计划移除故障维修、工单关联计划、文档归档范围与误归档恢复等模块。

```bash
python -m pytest backend/tests/ -q
```

> 新增回归测试文件：`test_corrective_plan_removed.py`（故障维修计划移除）、`test_document_archive_scope.py`（同名归档、误归档恢复、管理员/非管理员删除权限）；`test_p2_preview.py` 扩展了 `.docx`、`.doc` 与 GBK 场景。

测试已从「临时验收脚本」转为**长期资产**：每个功能模块对应一个 `test_*.py`，改动相关模块时必须同步更新并跑全量。

### 编写测试规范

```python
def test_something(client, db_session):
    # 1. 准备数据
    # 2. 执行请求
    # 3. 断言状态码与响应字段
    assert response.status_code == 200
```

夹具见 `backend/tests/conftest.py`，每个用例使用独立临时库，不触碰 `dms.db`。

---

## 日志与调试

| 日志 | 路径 | 内容 |
|------|------|------|
| 应用日志 | `logs/app.log` | 请求（含 trace_id）、SQL、业务流程 |
| 错误日志 | `logs/error.log` | 异常堆栈、500 错误 |
| 审计日志 | `audit_logs` 表 | 用户关键操作 |

每个请求的响应头带 `X-Trace-Id`，5xx 与 422 响应体也含 `trace_id`，可用它grep 日志定位：

```bash
grep "a1b2c3d4e5f6" logs/app.log
```

前端 JS 错误通过 `POST /api/v1/log/js-error` 上报，同样带 trace_id。

---

## 常见问题

### 启动报 `ModuleNotFoundError: No module named 'fastapi'`

确认已激活虚拟环境并从**项目根目录**安装依赖：`pip install -r backend/requirements.txt`。

### 数据库报错 `no such column`

旧库缺少新增列。启动时 `ensure_evolutionary_columns()` 会自动补列；确认后端已重启。若是全新字段，检查是否已加入 `EVOLUTIONARY_COLUMNS`。

### `require_role` 报错 not callable

检查是否多包了一层 `Depends()`，见[权限依赖](#权限依赖)。

### 用户手册页显示"渲染失败"

安装 `markdown`：`pip install markdown`。

### 前端空白页

确认 `frontend` 已 `npm install`，Vite 端口 5173 未被占用；浏览器控制台查看是否有 JS 错误上报。

### 端口被占用

```bash
# Windows
netstat -ano | findstr :8000
# Linux
lsof -i :8000
```

### 导出 Excel 报 int 不是 iterable

检查 `export_to_excel_bytes()` 参数顺序：`(prefix, title, headers, rows, column_widths)`。

---

*相关阅读：[架构文档](./ARCHITECTURE.md) · [API 参考](./API_REFERENCE.md) · [部署指南](./DEPLOYMENT.md)。*
