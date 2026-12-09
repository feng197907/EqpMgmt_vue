# Atlas CMMS 与本地 EqpMgmt_vue 功能对比报告

> 对比对象：
> - 参考方：[Grashjs/cmms](https://github.com/Grashjs/cmms) — Atlas CMMS（开源版 v1.x，AGPLv3）
> - 本方：本地 `EqpMgmt_vue-main`（FastAPI + Vue 3，GMP 设备档案文档管理系统 DMS）
>
> 核对方式：直接读取 cmms 仓库的 `model` / `controller` / `enums` 源码，与本地 `backend/app/models`、`backend/app/api`、`frontend/src/pages` 逐项对照。所有结论都有代码出处，不依赖 README 宣传。

---

## 一、结论摘要

**两个系统不是同类产品，不能按"谁功能多"直接比较。**

| 维度 | Atlas CMMS | 本地 EqpMgmt_vue |
|---|---|---|
| 定位 | 通用维护管理（"Jira for technicians"） | GMP 合规设备档案与文档管理 |
| 出发点 | **工单**（谁在什么时候做什么） | **记录与合规**（谁批准了什么、能否追溯） |
| 强项 | 维护执行闭环、预防性维护自动化、成本与可靠性分析 | 文档版本管控、审批流、电子签名、审计留痕 |
| 弱项 | 合规性薄弱（签名不可靠、无版本管控） | 维护执行侧非常薄（无工单、无检查项、无计量表） |

**一句话结论**：Atlas 值得借鉴的是**维护执行侧（工单 / 检查项 / 计量表 / 停机 / 成本）**；它的多租户、订阅计费、移动 App、白标等"SaaS 能力"对本项目无价值，不要照搬。而本项目的**电子签名锁定、文档版本历史、审计前后值**是 Atlas 明显不具备的，属于护城河，不能因为"对齐 Atlas"而削弱。

---

## 二、技术栈对比

| 项 | Atlas CMMS | 本地项目 | 判断 |
|---|---|---|---|
| 后端 | Java 17+ / Spring Boot 3（60+ 个 Controller） | Python 3.12 / FastAPI | 不可迁移，成本极高 |
| ORM | Hibernate + Envers（实体级审计） | SQLAlchemy + Alembic | — |
| 数据库 | PostgreSQL（必需） | SQLite / MySQL / PostgreSQL | 本地更灵活 |
| 对象存储 | MinIO / GCS | 本地文件系统 | 本地弱，多节点部署需补 |
| 前端 | React + TypeScript（MUI） | Vue 3 + Element Plus | — |
| 移动端 | React Native（独立 App，上架商店） | 响应式 Web | 不建议跟进 |
| 国际化 | 16 种语言（i18n 框架） | 中文单语 | 单厂自用无需 |
| 多租户 | Company / Subscription / License / 白标 | 单租户 | 不需要 |
| 部署 | Docker Compose（含 Nginx、Postgres、MinIO） | 裸机 uvicorn + 前端静态包 | **建议借鉴**（见 P2） |
| 许可证 | AGPLv3 + 商业双授权 | 自有 | **注意**：AGPL 有传染性，不能直接复制其代码 |

> ⚠️ **许可证提醒**：Atlas 是 AGPLv3。可以读它的**设计思路**，但**不能把它的源码搬进你的闭源商业产品**，否则须整体开源。下面的建议全部是"按思路自己实现"，不是移植代码。

---

## 三、逐模块对比

### 3.1 资产 / 设备管理

Atlas 的 `Asset`（`api/.../model/Asset.java`）字段极为丰富：

| 能力 | Atlas | 本地 `devices` 表 | 差距 |
|---|---|---|---|
| 层级结构 | `parentAsset`（父子资产树） | 无 | **缺** |
| 位置 | `location`（独立 Location 实体）+ `area` 区域 | `location` 单字符串字段 | **弱** |
| 分类 | `AssetCategory` 树形分类 | 无 | **缺** |
| 责任人 | `primaryUser` + `assignedTo[]` + `teams[]` | 无 | **缺** |
| 成本 | `acquisitionCost` 购置成本 + `deprecation` 折旧 | 无 | **缺**（折旧不建议补） |
| 保修 | `warrantyExpirationDate` | 无 | **缺（建议补）** |
| 投运日期 | `inServiceDate`（用于算机龄） | 无 | **缺（建议补）** |
| 标识 | `barCode`、`nfcId`、`serialNumber`、`model`、`manufacturer`、`power` | 只有 `device_code`、`model` | **弱** |
| 状态 | 7 态：OPERATIONAL / DOWN / MODERNIZATION / STANDBY / INSPECTION_SCHEDULED / COMMISSIONING / EMERGENCY_SHUTDOWN | 7 态：active / maintenance / inactive / retired / debug / standby / repair | **基本对齐**（语义各适其场景） |
| 停机 | `AssetDowntime` 独立实体（时长+原因） | 无 | **缺（建议补）** |
| 计量表 | `Meter` + `Reading`（读数历史+触发工单） | 无 | **缺（建议补）** |
| 附件 | `files[]` + 自定义字段 | 文档中心关联（更强） | 本地更强 |
| 自定义字段 | `CustomField`（用户自定义） | 无，加字段要改表 | **缺** |

### 3.2 维护 / 工单

这是**最大差距所在**。

| 能力 | Atlas | 本地 | 差距 |
|---|---|---|---|
| 核心对象 | `WorkOrder`（工单） | `maintenance_plans` + `maintenance_records` + `repair_records` | **架构级差异** |
| 工单状态 | 4 态：OPEN / IN_PROGRESS / ON_HOLD / COMPLETE | 计划只有 `is_active` / `is_closed` 布尔 | **缺** |
| 指派 | `primaryUser` + `assignedTo[]` + `team` | 只有 `created_by` / `performed_by` 事后记录 | **缺** |
| 优先级 | `Priority` 枚举 + `dueDate` + `estimatedStartDate` + `estimatedDuration` | 只有 `interval_days` 周期 | **缺** |
| 检查项 / 步骤 | `Task`（6 型：SUBTASK / NUMBER / TEXT / **INSPECTION** / MULTIPLE / METER）+ `Checklist` | 只有 `content` 一段文本 | **缺（最高价值）** |
| 工时 | `Labor`（人员+时长+费率） | 无 | **缺** |
| 成本 | `AdditionalCost` + 工时成本 + 备件成本 | 只有备件成本 | **部分缺** |
| 超期判定 | `isCompliant()` = 完成时间 ≤ 截止日期 | `calc_urgency()` 按到期日算三档（正常/即将/已过期） | **弱**（只有提示，无"按时完成率"） |
| 预防性维护 | `PreventiveMaintenance` + `Schedule`：日/周/月/年 + 周内指定日 + **基于计划日期或完成日期** + 提前 N 天生成 + **计量表触发** | 仅"固定间隔天数 + 下次到期日" | **缺（建议补）** |
| 自动生成 | 定时 Job 按 Schedule 自动建工单 | 无，靠提醒中心提示人工建 | **缺** |
| 维护类型 | 工单不分类，靠 Category | preventive / corrective / inspection 三类 | 本地够用 |
| 维修记录 | 并入工单 | 独立 `repair_records` | 本地够用 |
| 历史 | `WorkOrderHistory`（字段级变更） | 维护记录表 | 本地够用 |
| 分析 | `WOAnalyticsController`（完成率、平均修复时长、超期率） | 无 | **缺** |

### 3.3 备件与采购

| 能力 | Atlas | 本地 | 差距 |
|---|---|---|---|
| 备件主数据 | `Part`：cost、quantity、minQuantity、unit、area、barcode、nonStock | `spare_parts`：code/name/category/spec/unit/brand/安全库存/加权均价/供应商 | **本地不弱** |
| 库存流水 | `PartTransaction` + `PartQuantity` | `spare_part_inbound` + `spare_part_consumption` | **基本对齐** |
| 预警 | 低于 minQuantity 告警 | `SparePartAlert` + 预警中心 | **本地更强** |
| 采购单 | `PurchaseOrder` + `PurchaseOrderCategory` + 审批 | 无 | **缺** |
| 供应商 | `Vendor` 独立实体（多对多挂到资产/备件） | `supplier_name/contact/phone/doc_path` 三个文本字段 | **弱** |
| 组合件 | `MultiParts`（BOM 组合） | 无 | **缺（可选）** |
| 成本分析 | `PartAnalyticsController` | 已做成本统计 + 导出 | **基本对齐** |

### 3.4 请求 / 报修

| 能力 | Atlas | 本地 |
|---|---|---|
| 报修请求 | `Request` + `RequestPortal`（免登录门户 + 自定义表单字段 + `RequestPortalField`） | **完全缺失** |
| 请求转工单 | `WorkOrder.parentRequest` 关联 | 无 |

> 价值判断：如果产线操作工需要提报故障，现在只能口头/微信，无法追溯。这块对 GMP 场景其实有价值（故障报告本身是记录）。

### 3.5 文档与合规 —— 本方优势区

| 能力 | Atlas | 本地 EqpMgmt_vue |
|---|---|---|
| 文档中心 | `File` 仅作为附件 | **独立文档模块**：类型、版本、状态、下载计数 |
| 版本历史 | 无 | **`document_versions` 表** + 上传自动归档 + 历史版本下载 + 变更原因 |
| 文档审批 | 无 | **多级审批流**（`approval_steps`，按角色分步） |
| 电子签名 | `WorkOrder.signature` **仅一个字符串字段** | **独立签名表**：签名含义、签署人快照、IP、不可删除 |
| 签名防抵赖 | 无密码二次验证、无失败锁定 | **3 次密码错误锁 5 分钟** + 管理员解锁 + 审计留痕 |
| 审计追踪 | Envers 自动记录实体变更（有数据，无查询界面） | **审计日志模块**：前后值、原因、时间范围/目标类型筛选、xlsx 导出、导出留痕 |
| 校准到期 | 无（可借 PM 实现） | **`calibration_due_date`** + 提醒中心聚合 |
| 文档借阅 | 无 | **借阅/归还/逾期** 全流程 |
| 提醒中心 | 邮件/推送通知 | **提醒中心页**：校准/维护到期、待审批、借阅逾期、备件预警、待变更 |
| 密码重置申请 | 邮件 token 自助 | **申请-管理员审批**双流程 |

**结论：3.5 整块不要动。** Atlas 在 21 CFR Part 11 意义上是**不合格**的——它的"签名"只是工单完成时存的一个字符串，可被后续 API 请求覆盖，没有签名含义、没有密码二次验证、没有防重放。它自称适用于 healthcare facilities，但那是设施维护语义，不是 GMP 记录合规。

### 3.6 权限与用户

| 能力 | Atlas | 本地 |
|---|---|---|
| 角色 | `Role` 自定义，可建任意角色 | 固定 7 角色 |
| 权限粒度 | **细粒度**：`viewPermissions` / `viewOtherPermissions` / `editOtherPermissions` / `deleteOtherPermissions` × `PermissionEntity`（十余种实体） | 粗粒度：角色 → 路由前缀白名单 |
| 数据隔离 | 多租户 `Company` 天然隔离 | 单租户，无隔离需求 |
| 用户邀请 | `UserInvitation` + 邮件 | 管理员直接建号 |
| SSO / LDAP | OAuth2（Google/Microsoft）+ LDAP | 无（**看客户是否需要**） |
| API Key | `ApiKey` 供外部系统调用 | 无 |
| 团队 / 班次 | `Team` + `ShiftConfiguration` + `ShiftException` | 无 |

> 细粒度权限这块，上一轮已评估过：改造风险高、当前 7 角色够用。**维持现状，除非出现"同一角色不同人权限不同"的真实需求。**

### 3.7 平台与集成

| 能力 | Atlas | 本地 | 建议 |
|---|---|---|---|
| 通知 | `Notification` 站内 + Push token + 邮件（SMTP/SendGrid） | 站内提醒中心 | **可选补邮件/企业微信** |
| Webhook | `WebhookEndpoint`（事件外推） | 无 | 不建议（无明确下游） |
| 工作流引擎 | `Workflow` + `WorkflowCondition` + `WorkflowAction`（条件-动作可配置） | 硬编码审批流 | 不建议（过度设计） |
| 导入 | `ImportController`（CSV/Excel 批量导入实体） | 无 | **建议补**（设备/备件首次录入很痛） |
| 导出 | `ExportController` | 已有审计/备件/维护三类 xlsx | **已对齐** |
| 移动端 | React Native App | 响应式 Web | **建议做 PWA**，不做原生 |
| 地图 / 平面图 | `Location` + Google Maps + `FloorPlan` | 无 | 不建议 |
| 演示数据 | `DemoController` | 无 | 可选（便于客户演示） |

---

## 四、缺口分级与建议

### P1 — 值得补，直接提升业务能力

| # | 缺口 | 为什么值得补 | 工作量 |
|---|---|---|---|
| 1 | **工单化**：把"计划→记录"升级为 WorkOrder（状态/指派/优先级/截止日/完成人） | 现在维护只有"做了没做"，没有"谁在做、做到哪、超期没"。这是 Atlas 最核心的价值 | 5–8 人日 |
| 2 | **检查项模板**（Task 6 型，重点 INSPECTION 型） | GMP 要求操作步骤化、有判定标准、有记录。目前只有一段自由文本 `content`，无法证明"按 SOP 执行" | 4–6 人日 |
| 3 | **计量表与读数**（Meter + Reading + 读数触发） | 你有 `metrology_engineer` 角色却没有计量功能；校准按读数触发是行业刚需 | 3–5 人日 |
| 4 | **停机记录与可靠性**（AssetDowntime + MTBF/MTTR） | 设备可靠性指标是质量体系与精益改善的输入，现在完全没有 | 2–3 人日 |
| 5 | **设备字段扩充**：保修到期、投运日期、序列号、制造商、分类、责任人 | 现在 `devices` 只有 8 个字段，连序列号都没有，设备台账无法支撑审计 | 1–2 人日 |
| 6 | **Schedule 增强**：周/月/年周期、基于完成日期起算、提前 N 天生成、自动建单 | 现在只有固定天数，实际场景"每季度""每年""上次完成后 90 天"都表达不了 | 3–4 人日 |
| 7 | **导入**：设备/备件 Excel 批量导入 | 首次录入几百台设备靠手填不现实 | 2 人日 |

### P2 — 可选，看业务是否真的需要

| # | 缺口 | 触发条件 | 工作量 |
|---|---|---|---|
| 8 | 采购单 + 供应商主数据 | 备件采购需要审批留痕、需要按供应商统计 | 5–7 人日 |
| 9 | 报修门户（免登录提交） | 产线人员需要自助提报故障 | 3–5 人日 |
| 10 | 邮件/企业微信通知 | 到期提醒需要推送到人，不能只靠登录看 | 2–3 人日 |
| 11 | 自定义字段 | 字段变更频繁，不想每次改表 | 3–4 人日 |
| 12 | 工单/设备分析看板 | 需要对外汇报完成率、超期率、成本趋势 | 2–3 人日 |
| 13 | Docker Compose 部署 | 要交付给客户本地部署 | 1–2 人日 |
| 14 | PWA（离线+安装到桌面） | 车间平板使用 | 2 人日 |

### 不建议补 —— 明确说"不做"的理由

| 能力 | 不做的理由 |
|---|---|
| 多租户 / 订阅计费 / 白标 | 单厂自用；引入后所有查询都要带 tenant 过滤，改造面 100% |
| React Native 移动 App | 双端维护成本高，PWA 可覆盖 90% 场景 |
| Google Maps / 车间平面图 | 制药车间按房间编号即可，地图无实际价值 |
| 折旧（Deprecation） | 固定资产折旧属财务系统职责，放进 DMS 会产生两套口径 |
| 16 语言 i18n | 单厂中文；i18n 会让所有文案改动成本翻倍 |
| 可配置工作流引擎 | 审批流是 GMP 固定流程，可配置反而带来"配置错误导致流程不合规"的风险 |
| Webhook / Zapier / API Key | 无明确下游系统，先做等于做无用功 |
| Envers 全实体审计 | 已有审计日志表；Envers 会为每个实体生成 `_AUD` 表，表数量翻倍 |

---

## 五、如果只做三件事

按投入产出排序，建议顺序：

1. **检查项模板（Task/Checklist）** — 最小改动、最大合规收益。在现有 `maintenance_records` 上挂"检查项结果表"，就能把"做完了"变成"按 SOP 逐项做完了，每项有判定"。
2. **工单化** — 把维护计划执行过程变成有状态、有指派、有截止日的对象。这一步做完，提醒中心、超期统计、人员绩效才有数据基础。
3. **计量表与读数** — 打通 `metrology_engineer` 角色，让校准从"记日期"变成"记读数并按偏差触发"。

这三件做完，维护侧能力大致达到 Atlas 的 70%，同时保留你现有的合规优势。

---

## 六、反向提醒：Atlas 的合规短板

如果将来有人建议"直接用 Atlas CMMS 替代自研"，请指出这几点：

1. **签名不可靠**：`WorkOrder.signature` 是一个普通字符串字段，随工单更新可被覆盖；无签名含义、无签署人身份快照、无密码二次验证、无失败锁定。不满足 21 CFR Part 11 §11.200（双要素）与 §11.70（签名与记录绑定）。
2. **无文档版本管控**：`File` 只是附件，没有版本链、没有变更原因、没有旧版归档。GMP 文档必须可追溯历史版本。
3. **审计追踪不可用**：Envers 记录了数据变化，但没有面向 QA 的查询/筛选/导出界面，审计时无法快速举证。
4. **无校准概念**：只能借预防性维护近似实现，缺少校准证书、标准器、不确定度等计量要素。
5. **AGPLv3**：二次开发后若对外提供服务，须开源全部修改。

---

## 七、附：功能计分卡（粗略）

| 功能域 | Atlas | 本地 | 说明 |
|---|---|---|---|
| 资产管理 | ★★★★★ | ★★☆☆☆ | 字段与层级差距大 |
| 维护执行 | ★★★★★ | ★★☆☆☆ | 无工单、无检查项 |
| 预防性维护 | ★★★★☆ | ★★☆☆☆ | 周期表达能力弱 |
| 备件管理 | ★★★★☆ | ★★★★☆ | 本地有加权均价与预警，更强 |
| 采购/供应商 | ★★★★☆ | ★☆☆☆☆ | 供应商仅文本字段 |
| 文档管控 | ★☆☆☆☆ | ★★★★★ | 本地压倒性优势 |
| 合规与审计 | ★★☆☆☆ | ★★★★★ | 本地压倒性优势 |
| 权限体系 | ★★★★★ | ★★★☆☆ | 粗粒度够用 |
| 集成/开放 | ★★★★☆ | ★★☆☆☆ | 本地仅导出 |
| 多端 | ★★★★★ | ★★★☆☆ | 响应式 Web |
| 部署运维 | ★★★★☆ | ★★☆☆☆ | 本地无容器化 |

> 计分仅用于快速定位，不代表整体优劣——两类系统在同一张表上打分本身不公平。

---

*报告生成时间：2026-12-09 ｜ 依据 commit：cmms 仓库当前 main 分支源码、本地 EqpMgmt_vue-main 已推送版本 55d2830*
