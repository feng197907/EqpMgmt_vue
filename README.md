---
AIGC:
    Label: "1"
    ContentProducer: 001191440300708461136T1XGW3
    ProduceID: 271e30e7ab75d869e436a4d3f3508f69_7731b87d631f11f18c3c5254007bceed
    ReservedCode1: QAsjDuo19VLyObP/NftI6PR9HApieHP27MQgdPmOSYokcg+8QELOwInTIi2ZI9+MkprXJc6zf7wwoV4R41V6pLrrNb3n/qNT09BNzk2zJDQ06RyjwhIpNeGIVxcn7KW/C28Gnh4snt/5IYoU37p8kl/ey3Xoj1XIMMUYohjZ/ofLGVAuPQSZ0XBzJIA=
    ContentPropagator: 001191440300708461136T1XGW3
    PropagateID: 271e30e7ab75d869e436a4d3f3508f69_7731b87d631f11f18c3c5254007bceed
    ReservedCode2: QAsjDuo19VLyObP/NftI6PR9HApieHP27MQgdPmOSYokcg+8QELOwInTIi2ZI9+MkprXJc6zf7wwoV4R41V6pLrrNb3n/qNT09BNzk2zJDQ06RyjwhIpNeGIVxcn7KW/C28Gnh4snt/5IYoU37p8kl/ey3Xoj1XIMMUYohjZ/ofLGVAuPQSZ0XBzJIA=
---

# 设备档案文档管理系统 (DMS)

<div align="center">

![Python](https://img.shields.io/badge/Python-3.12-blue.svg)
![FastAPI](https://img.shields.io/badge/FastAPI-0.115-teal.svg)
![Vue](https://img.shields.io/badge/Vue-3.5-green.svg)
![Element Plus](https://img.shields.io/badge/Element_Plus-2.9-blueviolet.svg)
![MySQL](https://img.shields.io/badge/MySQL-8.0-orange.svg)
![License](https://img.shields.io/badge/License-MIT-yellow.svg)

**面向制药企业的 GMP 合规设备档案与文档管理系统**

FastAPI + Vue 3 前后端分离 · JWT 认证 · RBAC 权限 · 电子签名 · 审计追踪

[快速开始](#快速开始) · [界面预览](#界面预览) · [功能概览](#功能概览) · [项目结构](#项目结构) · [API 文档](#api-文档)

</div>

---

## 界面预览

> 截图取自实际运行系统（`admin` 角色 + 制药场景演示数据），桌面端 1440–1600 宽，移动端 390 宽（@2x）。

<div align="center">
  <img src="docs/screenshots/login.png" alt="登录页" width="100%">
  <br>
  <sub>登录页：左侧品牌区展示设备全生命周期与 21 CFR Part 11 合规要点</sub>
</div>

<div align="center">
  <img src="docs/screenshots/dashboard.png" alt="仪表盘" width="100%">
  <br>
  <sub><b>仪表盘</b>：设备 / 文档 / 待审批 / 预警四项总量，下接质量效率 KPI —— 校准合格率、维护按时率、超期事项、备件成本 6 个月趋势</sub>
</div>

<div align="center">
  <img src="docs/screenshots/dashboard-overdue.png" alt="超期事项明细" width="100%">
  <br>
  <sub><b>超期明细</b>：KPI 卡片上的「超期 7」点开即展开工单 / 维护计划 / 校准三类逾期项，按逾期天数倒序，一行一个「去处理」直达对应页面</sub>
</div>

<div align="center">
  <img src="docs/screenshots/reminders.png" alt="提醒中心" width="100%">
  <br>
  <sub><b>提醒中心</b>：校准、维护、待复审、审批、借阅、备件预警、设备变更七类待办聚合，按紧迫度三档着色</sub>
</div>

<table>
  <tr>
    <td width="50%">
      <img src="docs/screenshots/device-list.png" width="100%" alt="设备管理">
      <br><sub><b>设备管理</b>：11 项台账扩展字段、7 种状态、分页检索，支持批量导入与勾选贴标</sub>
    </td>
    <td width="50%">
      <img src="docs/screenshots/device-detail.png" width="100%" alt="设备详情">
      <br><sub><b>设备详情</b>：台账信息 + 维护计划/历史/维修/时间线/可靠性共六个页签，右上角一键出设备二维码</sub>
    </td>
  </tr>
  <tr>
    <td>
      <img src="docs/screenshots/device-timeline.png" width="100%" alt="设备时间线">
      <br><sub><b>设备时间线</b>：文档、维护、维修、校准、工单、状态变更、电子签名按时间倒序汇总</sub>
    </td>
    <td>
      <img src="docs/screenshots/device-reliability.png" width="100%" alt="设备可靠性">
      <br><sub><b>设备可靠性</b>：MTBF / MTTR / 可用率按 30–365 天窗口统计，附故障类别分布</sub>
    </td>
  </tr>
  <tr>
    <td>
      <img src="docs/screenshots/document-center.png" width="100%" alt="文档管理">
      <br><sub><b>文档管理</b>：手册/校准/证书分类，草稿→待审批→生效→归档状态链，PDF、图片、纯文本与 Word 在线预览</sub>
    </td>
    <td>
      <img src="docs/screenshots/maintenance.png" width="100%" alt="维护管理">
      <br><sub><b>维护管理</b>：维护计划、执行记录与维修登记，底部附设备可靠性汇总</sub>
    </td>
  </tr>
  <tr>
    <td>
      <img src="docs/screenshots/work-orders.png" width="100%" alt="维护工单">
      <br><sub><b>维护工单</b>：待开始/进行中/待验收/已逾期四类计数，检查项逐项执行、验收闭环</sub>
    </td>
    <td>
      <img src="docs/screenshots/calibration.png" width="100%" alt="计量校准">
      <br><sub><b>计量校准</b>：量程/允差/不确定度/标准器有效期，到期三档着色，档案与记录分离</sub>
    </td>
  </tr>
  <tr>
    <td>
      <img src="docs/screenshots/approval.png" width="100%" alt="审批任务">
      <br><sub><b>审批任务</b>：文档审批与设备状态变更双流程，审批需电子签名</sub>
    </td>
    <td>
      <img src="docs/screenshots/borrowing.png" width="100%" alt="借阅管理">
      <br><sub><b>借阅管理</b>：文档资产借出/归还追踪，逾期自动进提醒中心</sub>
    </td>
  </tr>
  <tr>
    <td>
      <img src="docs/screenshots/spare-parts.png" width="100%" alt="备件管理">
      <br><sub><b>备件管理</b>：台账、安全库存预警、入库/消耗与加权均价成本核算</sub>
    </td>
    <td>
      <img src="docs/screenshots/audit-logs.png" width="100%" alt="审计日志">
      <br><sub><b>审计日志</b>：30+ 动作全覆盖，记录操作前后值与原因，可导出 Excel</sub>
    </td>
  </tr>
  <tr>
    <td>
      <img src="docs/screenshots/users.png" width="100%" alt="用户与权限">
      <br><sub><b>用户与权限</b>：7 类角色分配、密码重置申请审批</sub>
    </td>
    <td>
      <img src="docs/screenshots/settings.png" width="100%" alt="系统设置">
      <br><sub><b>系统设置</b>：业务规则开关 + 主动通知通道（企微 / 钉钉 / 邮件）配置与连通性测试</sub>
    </td>
  </tr>
  <tr>
    <td colspan="2" align="center">
      <img src="docs/screenshots/mobile-dashboard.png" alt="移动端" width="300">
      <br><sub><b>移动端</b>：抽屉式导航 + 单列 KPI 布局，超期卡片与趋势图自适应，手机可直接处理待办</sub>
    </td>
  </tr>
</table>

---

## 技术栈

| 层级 | 技术 | 说明 |
|------|------|------|
| **后端框架** | FastAPI 0.115 | 异步 Python Web 框架，自动生成 OpenAPI 文档 |
| **ORM** | SQLAlchemy 2.0 | 声明式模型，连接池管理 |
| **数据库** | SQLite（默认）/ MySQL 8.0（可选） | SQLite 零配置开发，MySQL 可通过环境变量启用 |
| **认证** | JWT (python-jose) | Access Token + Refresh Token 双令牌机制 |
| **密码** | passlib bcrypt + werkzeug | 兼容旧版 scrypt 哈希，新密码使用 bcrypt |
| **前端框架** | Vue 3.5 + Vite | Composition API，极速开发体验 |
| **UI 组件** | Element Plus 2.9 | 企业级 Vue 3 组件库 |
| **迁移工具** | Alembic | 数据库版本管理与增量迁移 |
| **Excel 导出** | openpyxl | 统一蓝底表头 / 冻结首行 / 自动筛选 |
| **文档渲染** | Markdown | 应用内用户手册实时渲染（mtime 缓存） |

---

## 功能概览

### 核心模块

| 模块 | 功能 | 说明 |
|------|------|------|
| **设备管理** | 新增/编辑/7 状态管理 | 完整的设备生命周期管理，列表分页 + 关键词搜索 + Excel 台账导出 |
| **设备变更** | 状态变更审批流 | 变更申请 + 审批 + 电子签名 |
| **设备维护** | 维护计划与执行 | 预防性维护/校准/定期检查周期计划，下次到期按周期自动计算；故障维修统一由维修记录登记；支持备件消耗与历史导出 |
| **备件管理** | 库存/入库/消耗/预警/成本统计 | 加权平均价、批量消耗、Excel 导出 |
| **文档中心** | 上传/下载/版本历史/在线预览 | PDF、图片、纯文本、Word（`.docx` 提取正文文本，`.doc` 需 LibreOffice）内联预览；同名旧版本自动归档，不同名称文档互不影响；删除仅管理员可用 |
| **借阅管理** | 借出/归还 | 文档资产追踪，逾期提醒 |
| **审批流程** | 审批 + 强制电子签名 | 密码二次验证，3 次失败锁定 5 分钟 |
| **仪表盘** | 统计概览 + 质量效率 KPI | 校准合格率、维护按时完成率、超期事项（可展开明细）、备件成本趋势 |
| **提醒中心** | 七类待办聚合 | 校准/维护到期、文档复审、待审批、借阅、备件预警、待变更；列表带「对应对象」入口直达对应计划/校准/文档/审批等页面 |
| **维护工单** | 检查项逐项执行 + 验收闭环 | 预防性维护/日常点检/校准前检查模板，可关联维护计划并自动带出到期日，验收合格滚动计划到期日 |
| **计量校准** | 校准档案与校准记录 | 量程/允差/不确定度/标准器，到期提醒与合格率 |
| **设备可靠性** | MTBF / MTTR / 可用率 | 按 30/90/180/365 天窗口统计，支持故障类别分布；维护管理页只统计当前选中设备 |
| **设备时间线** | 单设备全事件视图 | 文档/维护/维修/校准/工单/状态变更/签名按时间倒序汇总 |
| **主动通知** | 企业微信 / 钉钉 / 邮件 | 每日定时推送提醒汇总，支持页面预览与立即推送 |
| **审计日志** | 多维筛选 + Excel 导出 | 时间/目标类型筛选，导出行为留痕 |
| **用户手册** | 系统内 Markdown 渲染 | 修改文档后实时生效，无需重启 |

### 设备二维码与批量贴标

设备详情页右上角「设备二维码」可查看 / 复制内容 / 下载 PNG。设备列表支持勾选后「批量打印贴标」：可选 2/3/4 列、A4 标签排版（含二维码 + 编码 + 名称 + 位置），单次上限 120 张，在打印对话框中直接打印或另存 PDF。

二维码含 **11 项台账信息**，顺序与设备详情页一致：`CODE=…;NAME=…;STATUS=…;MODEL=…;LOC=…;ID=…;SERIAL=…;MFR=…;SUPPLIER=…;COMMISSION=…;WARRANTY=…`（运行状态、设备 ID、出厂序列号、制造商、供应商、投运日期、保修到期为扫码后查看用；前四项与扫码录入规则一致，现场贴标后仍可直接定位设备）。纸质标签仍只印编码 / 名称 / 位置三项。

原有能力仍保留：设备编码栏支持扫码枪直接扫描，也可点「摄像头扫码」识别二维码与 Code128 / EAN 等一维码。识别内容按以下规则填入：

- **纯文本**（如 `HPLC-001`）→ 只填设备编码，其余字段手工补；EAN-13 等容量小的一维码建议用这种
- **键值串** → 一次填满四个字段：`CODE=HPLC-001;NAME=液相色谱仪;MODEL=1260;LOC=理化室`（分隔符支持 `;` `|` 换行，键名也支持中文）
- **JSON** → 键名为 `device_code` / `device_name` / `model` / `location`

摄像头需在 HTTPS 环境授权，权限被拒时可在扫码窗内手动粘贴码内容。编辑模式下设备编码只读，扫码只更新其余字段。

### 角色权限

| 角色 | 核心权限 |
|------|----------|
| **管理员** (admin) | 全部功能 |
| **QA经理** (qa_manager) | 文档审批、质量审批、报告查看 |
| **设备工程师** (equipment_engineer) | 设备操作、校准、维护 |
| **验证工程师** (validation_engineer) | IQ/OQ/PQ、文档审批 |
| **计量工程师** (metrology_engineer) | 设备校准、计量管理 |
| **生产主管** (production_supervisor) | 生产审批、文档审批、报告查看 |
| **文档管理员** (archivist) | 文档上传、归档管理 |

### 审计追踪

所有关键操作均记录审计日志，包含操作人、时间、IP、操作前后数据对比。

### 主动通知配置

系统设置页新增「主动通知」卡片，可选配三种通道（可同时开启）：

| 通道 | 配置项 | 说明 |
|------|--------|------|
| 企业微信 | `notify_wecom_webhook` | 群机器人 Webhook，支持 markdown 消息 |
| 钉钉 | `notify_dingtalk_webhook` | 群机器人 Webhook，需粘贴含签名的完整地址 |
| 邮件 | `notify_email_to` + `smtp_*` | 收件人逗号分隔；支持 SSL(465) / STARTTLS(587) |

- 推送时间由 `notify_daily_time` 控制（默认 08:30），后端启动时会在 lifespan 中拉起后台任务，每分钟检查一次，成功后写 `notify_last_sent_at` 保证同一天不重复推送。
- 无待办事项时自动跳过；需要验证通道连通性可在页面点「立即推送」（强制发送）。
- 推送内容与提醒中心同源：30 天内到期维护/校准/文档复审（按逾期、今日、7 日内、30 日内分桶）、待审批、逾期工单、借阅超期、备件预警。
- Webhook 与 SMTP 密码在接口与页面中均脱敏显示，保存时会忽略 `***` / `******` 占位值，不会覆盖原配置。

---

## 快速开始

### 环境要求

- Python 3.12+
- Node.js 16+
- SQLite（默认，无需单独安装数据库）；MySQL 8.0+（可选）

### 安装步骤

```bash
# 1. 创建虚拟环境
python -m venv .venv
.venv\Scripts\activate      # Windows
# source .venv/bin/activate  # Linux/Mac

# 2. 安装后端依赖
pip install -r backend/requirements.txt

# 3. 可选：配置环境变量（复制示例文件并修改）
cp .env.example .env
# 默认使用项目根目录的 dms.db；如使用 MySQL，编辑 DATABASE_URL

# 4. 启动后端时会自动创建所需数据表
# 使用 MySQL 时，先创建数据库并在 .env 中配置连接地址
```

### 启动项目

**Windows（推荐）**：

```bash
start.bat
```

双击项目根目录的 `start.bat` 也可以启动。脚本会在单独窗口运行前后端；默认数据库为项目根目录下的 `dms.db`，不会结束已占用端口的其他进程。使用期间请保持后端和前端窗口打开。

**手动启动**：

```bash
# 终端 1：启动后端
uvicorn backend.app.main:app --host 0.0.0.0 --port 8000 --reload

# 终端 2：启动前端
cd frontend
npm install
npm run dev
```

### 访问系统

| 服务 | 地址 |
|------|------|
| 前端界面 | http://localhost:5173 |
| 后端 API | http://localhost:8000 |
| API 文档 (Swagger) | http://localhost:8000/docs |
| API 文档 (ReDoc) | http://localhost:8000/redoc |

### 默认账号

首次启动时，系统会自动创建以下账号：

| 角色 | 用户名 | 密码 |
|------|--------|------|
| 管理员 | admin | admin123 |
| 设备工程师 | user | user123 |

> 默认账号首次登录会在响应中标记为需修改密码，请登录后到个人资料设置强密码。已有账号的密码不会被启动流程重置。

---

## 部署与更新

生产环境用 Docker Compose：`dms-backend`（FastAPI）+ `dms-frontend`（Nginx 托管构建产物并反代 `/api`），公网入口由宿主机 nginx `443` → `127.0.0.1:5000`。

### 推荐：git 拉取模式（本地 push，服务器 pull + 构建）

本地只管提交推送，服务器从 GitHub 拉源码、自己装依赖、构建前/后端镜像并重启。前端和后端一起更新，不用再打包上传 `dist`。

**首次配置（服务器上执行一次）：**

```bash
# 1. 安装 git 与 Node（Alibaba Cloud Linux 4 自带 Node 24）
dnf install -y git nodejs npm

# 2. 把部署目录初始化为 git 仓库（不会覆盖 .env.docker / dist / dms.db）
cd /opt/eqpmgmt
bash deploy/deploy-from-git.sh --init
```

**日常发布：**

本机 PowerShell 一条命令提交并推送：

```powershell
.\deploy\push.ps1                          # 自动提交所有改动并推送
.\deploy\push.ps1 -Message "修复扫码图标"   # 指定提交信息
.\deploy\push.ps1 -PushOnly                # 只推送（网络恢复后补推本地已有提交）
```

推送成功后，在服务器上执行：

```bash
cd /opt/eqpmgmt
bash deploy/deploy-from-git.sh             # 拉 origin/main → npm ci → build → 重建镜像 → 校验
```

`deploy/deploy-from-git.sh` 会依次：`git fetch` → 比对版本（无变化则跳过）→ `npm ci` + `npm run build` → `docker compose build` 前后端 → `up -d` → 健康检查 → 比对容器内 `index.html` hash。部署前会打印目标版本、**提交信息、提交作者与提交时间**，完成时再次显示提交信息。任一步失败自动回滚源码到上一版并重建旧镜像，数据库/上传文件（`dms_data` / `dms_uploads` / `dms_logs` 卷）不受影响。

回滚到指定版本 / 强制重新部署：

```bash
bash deploy/deploy-from-git.sh <commit-hash>   # 部署指定历史版本
FORCE_DEPLOY=1 bash deploy/deploy-from-git.sh  # 版本没变也强制重建
```

也可配置 GitHub webhook，push 后自动触发服务器脚本，连上面这条都省掉。

### 唯一管理员忘记密码（应急）

系统内的「忘记密码」申请需要**另一名管理员**登录后在「用户管理 → 密码重置申请」里审批。如果唯一的管理员忘记了密码，就没有任何人能完成审批，形成死锁。此时在服务器上直接重置（无需登录）：

```bash
cd /opt/eqpmgmt

bash deploy/reset-admin-password.sh                        # 重置 admin，自动生成 14 位强密码
bash deploy/reset-admin-password.sh --list-admins          # 先查看还有哪些管理员账号
bash deploy/reset-admin-password.sh --password 'Abc12345'  # 指定新密码
bash deploy/reset-admin-password.sh --username ops --create  # 新建一个管理员账号
```

脚本通过 `docker compose exec` 在 `dms-backend` 容器内直接修改数据库，不依赖 Web 登录，也不影响其他数据。重置后请立即用新密码登录，并在「个人中心」改成自己的密码。生产环境建议保留**至少两个管理员账号**，避免单点锁死。

### 应急：产物上传模式（服务器无法连 GitHub 时用）

服务器拉不到 GitHub 时，仍可用旧方式本地构建后上传产物：

```powershell
.\deploy\push-frontend.ps1              # 构建 → 打包 → 上传 → 重建镜像 → 校验
.\deploy\push-frontend.ps1 -SkipBuild   # 用现有 frontend/dist，不重新构建
.\deploy\push-frontend.ps1 -Backend     # 连同后端源码一起同步
```

服务器端执行体 `deploy/deploy-frontend.sh` / `deploy/deploy-backend.sh` 负责解包校验、原子替换、失败回滚与健康检查。默认目标 `root@101.201.48.64:/opt/eqpmgmt`，可用 `-HostName` / `-SshUser` / `-RemoteDir` 覆盖。

只想单独重建后端镜像（源码已手动同步）：

```bash
docker compose --env-file .env.docker build backend
docker compose --env-file .env.docker up -d backend
```

---

## 项目结构

```
EquipmentManagement-Django/
├── backend/                     # FastAPI 后端
│   └── app/
│       ├── main.py              # 应用入口（路由注册、中间件、lifespan）
│       ├── api/                 # API 路由层
│       │   ├── auth.py          # 登录/刷新令牌/个人资料
│       │   ├── users.py         # 用户管理
│       │   ├── devices.py       # 设备管理
│       │   ├── documents.py     # 文档管理
│       │   ├── approvals.py     # 审批流程
│       │   ├── maintenance.py   # 设备维护
│       │   ├── work_orders.py   # 维护工单与检查项
│       │   ├── calibration.py   # 计量校准档案与记录
│       │   ├── reliability.py   # 设备可靠性 MTBF/MTTR/可用率
│       │   ├── notifications.py # 主动通知配置与推送
│       │   ├── spare_parts.py   # 备件管理
│       │   ├── borrowing.py     # 借阅管理
│       │   ├── esign.py         # 电子签名
│       │   ├── device_changes.py # 设备状态变更
│       │   ├── dashboard.py     # 仪表盘
│       │   ├── audit.py         # 审计日志
│       │   ├── password.py      # 密码管理
│       │   ├── maintenance_export.py  # 维护类 Excel 导出
│       │   ├── manual.py        # 用户手册 HTML 渲染
│       │   ├── log.py           # 前端 JS 错误上报
│       │   └── deps.py          # 依赖注入（get_db, get_current_user）
│       ├── services/            # 业务逻辑层
│       │   ├── auth_service.py  # 认证服务
│       │   ├── user_service.py  # 用户服务
│       │   ├── device_change_service.py
│       │   ├── maintenance_service.py
│       │   ├── work_order_service.py    # 工单状态机、逐项执行、验收
│       │   ├── calibration_service.py   # 校准档案、到期计算、合格率
│       │   ├── reliability_service.py   # MTBF / MTTR / 可用率
│       │   ├── device_timeline_service.py # 单设备事件汇总
│       │   ├── kpi_service.py           # 仪表盘 KPI 与超期明细
│       │   ├── notification_service.py  # 每日提醒推送
│       │   └── ...
│       ├── schemas/             # Pydantic 数据模型（请求/响应）
│       ├── models/              # SQLAlchemy ORM 模型
│       │   ├── user.py          # 用户表
│       │   ├── device.py        # 设备表
│       │   ├── document.py      # 文档表
│       │   ├── approval.py      # 审批表
│       │   ├── maintenance.py   # 维护计划/记录/维修记录（含停机时段）
│       │   ├── work_order.py    # 检查项模板、工单、工单检查项
│       │   ├── calibration.py   # 校准档案、校准记录
│       │   ├── spare_part.py    # 备件/入库/消耗/预警
│       │   ├── borrowing.py     # 借阅记录
│       │   ├── esign.py         # 电子签名 + 锁定表
│       │   ├── device_change.py # 设备状态变更请求
│       │   ├── audit.py         # 审计日志/系统设置
│       │   └── password_reset.py
│       ├── middleware/          # 中间件
│       │   ├── rbac.py          # 基于角色的访问控制
│       │   └── audit.py         # 审计日志自动记录
│       ├── core/                # 核心配置
│       │   ├── config.py        # 应用配置（从 .env 加载）
│       │   └── security.py      # 密码哈希、JWT 令牌
│       ├── db/
│       │   ├── session.py       # 数据库引擎与会话工厂
│       │   └── schema.py        # 幂等列迁移（旧库自动补列）
│       └── utils/
│           └── excel_export.py  # 统一 Excel 导出（蓝底表头/冻结首行）
│
├── frontend/                    # Vue 3 前端
│   ├── src/
│   │   ├── api/                 # Axios API 调用封装
│   │   ├── pages/               # 页面组件
│   │   ├── router/              # Vue Router 路由配置
│   │   └── assets/              # 静态资源
│   ├── package.json             # 前端依赖
│   └── vite.config.js           # Vite 构建配置
│
├── alembic.ini                  # Alembic CLI 配置（URL 由 env.py 注入）
├── alembic/versions/            # 迁移：001 初始 / 002 签名合规 / 003 变更原状态
├── docs/                        # 文档
│   ├── 使用手册.md
│   ├── ARCHITECTURE.md
│   ├── DEVELOPMENT.md
│   ├── DEPLOYMENT.md
│   ├── API_REFERENCE.md
│   ├── 功能对比报告.md
│   ├── 验收报告.md
│   └── screenshots/             # README 界面预览截图
│
├── .env                         # 环境变量（不提交到版本控制）
├── .env.example                 # 环境变量示例
├── start.bat                    # Windows 一键启动脚本
├── start.ps1                    # PowerShell 启动脚本
└── test_startup.py              # 启动诊断脚本
```

---

## API 文档

启动后端后访问 Swagger UI 可查看完整 API：

```
http://localhost:8000/docs
```

### 主要 API 端点

| 模块 | 前缀 | 说明 |
|------|------|------|
| 认证 | `/api/v1/auth` | 登录、刷新令牌、个人资料、修改密码 |
| 用户 | `/api/v1/users` | 用户 CRUD |
| 设备 | `/api/v1/devices` | 设备管理、状态变更、分页查询、台账导出、批量导入、设备时间线 |
| 文档 | `/api/v1/documents` | 文档上传/下载/审批、在线预览、Excel 导出 |
| 审批 | `/api/v1/approvals` | 审批流程处理 |
| 维护 | `/api/v1/maintenance` | 维护计划（预防性维护/校准/定期检查）/记录/维修、停机时段、检查项模板与维护工单 |
| 维护工单 | `/api/v1/maintenance/work-orders` | 工单 CRUD、检查项执行、提交验收、全量统计 |
| 计量校准 | `/api/v1/calibration` | 校准档案与记录、到期提醒、档案导出 |
| 设备可靠性 | `/api/v1/reliability` | MTBF / MTTR / 可用率（按窗口统计） |
| 备件 | `/api/v1/spare-parts` | 备件库存/入库/消耗/预警 |
| 借阅 | `/api/v1/borrowing` | 文档借阅管理 |
| 签名 | `/api/v1/esign` | 签名记录、锁定状态、管理员解锁 |
| 审计 | `/api/v1`（无子前缀） | 审计日志筛选/导出、系统设置、全局搜索 |
| 仪表盘 | `/api/v1/dashboard` | 统计数据、提醒中心聚合、质量效率 KPI、超期事项明细 |
| 主动通知 | `/api/v1/notifications` | 通道配置、提醒预览、立即推送 |
| 权限 | `/api/v1/permissions` | 菜单权限与角色权限查询 |
| 密码 | `/api/v1/password` | 密码重置 |
| 设备变更 | `/api/v1/device-changes` | 状态变更申请与审批 |
| 维护导出 | `/api/v1/maintenance-export` | 维护计划/历史/维修 Excel 导出 |
| 用户手册 | `/api/v1/user-manual` | Markdown 渲染 HTML |
| 日志 | `/api/v1/log` | 前端 JS 错误上报 |

### 列表分页约定

设备、文档列表支持 `page` / `page_size`（默认 20，上限 200）与 `keyword` 组合查询：

- 不传 `page` → 返回数组，兼容旧调用与脚本
- 传 `page` → 返回 `{"items": [...], "total": 120, "page": 1, "page_size": 20}`

所有导出接口统一输出 xlsx（蓝底白字表头、细边框、冻结首行、自动筛选），文件名形如 `devices_20261211_184049.xlsx`。

完整端点清单见 [API 参考文档](docs/API_REFERENCE.md)。

---

## 数据库

### 数据库配置

默认使用 SQLite，数据库文件为项目根目录下的 `dms.db`，启动时自动创建。无需配置即可开发。

如需切换到 MySQL，在根目录 `.env` 中设置连接 URL：

```env
DATABASE_URL=mysql+pymysql://dms_user:your_password@127.0.0.1:3306/dms_db
SECRET_KEY=your-secret-key-here
JWT_ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=60
REFRESH_TOKEN_EXPIRE_MINUTES=10080
```

MySQL 数据库需要预先创建；SQLAlchemy 连接池配置仍可通过 `DB_POOL_SIZE`、`DB_MAX_OVERFLOW`、`DB_POOL_RECYCLE` 和 `DB_POOL_PRE_PING` 调整。

### 数据库表

| 表名 | 说明 |
|------|------|
| `users` | 用户表（含角色、权限、电子邮箱等） |
| `devices` | 设备表 |
| `documents` / `document_versions` | 文档表与不可变版本快照 |
| `approvals` / `approval_steps` | 审批流程 |
| `maintenance_plan` / `maintenance_record` / `repair_record` | 维护计划（仅预防性/校准/检查，故障维修由维修记录承载）/维护记录/维修记录（含停机起止，用于可靠性计算） |
| `checklist_templates` / `checklist_items` | 检查项模板与标准步骤 |
| `work_orders` / `work_order_items` | 维护工单（`plan_id` 可关联维护计划）与逐项执行结果 |
| `calibration_profiles` / `calibration_records` | 计量校准档案（每设备一条）与历次校准记录 |
| `spare_parts` / `spare_part_inbounds` / `spare_part_consumptions` / `spare_part_alerts` | 备件 |
| `borrow_records` | 借阅记录 |
| `electronic_signatures` | 电子签名 |
| `device_status_requests` | 设备状态变更 |
| `audit_logs` / `system_settings` | 审计与设置 |
| `esign_lockouts` | 签名锁定 |
| `password_resets` | 密码重置 |

---

## 常见问题

| 问题 | 解决方案 |
|------|----------|
| 启动报 MySQL 连接错误 | 确保 MySQL 服务已启动，`.env` 中 `DATABASE_URL` 配置正确 |
| `no such column` 错误 | 旧库缺少新增列；重启后端，`schema.py` 会自动补列 |
| 用户手册页显示「渲染失败」 | 缺少依赖，执行 `pip install markdown` |
| 登录报密码错误 | 检查 `SECRET_KEY` 是否与旧版一致；scrypt 哈希已兼容 |
| 前端页面空白 | 确认 `frontend` 已 `npm install`，且 Vite 端口未被占用 |
| CORS 错误 | 后端已配置 `localhost:5173` 和 `localhost:3000` 为允许源 |

---

## 参考文档

- [使用手册](docs/使用手册.md) — 面向业务用户的功能操作说明
- [API 参考](docs/API_REFERENCE.md) — 端点、参数与响应示例
- [架构文档](docs/ARCHITECTURE.md)
- [开发指南](docs/DEVELOPMENT.md)
- [部署指南](docs/DEPLOYMENT.md)
- [功能对比报告](docs/功能对比报告.md) — 与商用 CMMS（Atlas 等）的能力对照
- [验收报告](docs/验收报告.md)

---

## 开源协议

MIT License
*（内容由AI生成，仅供参考）*
