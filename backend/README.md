# DMS 后端（FastAPI）

基于 FastAPI + SQLAlchemy 2.0 的设备档案管理系统后端。API 统一前缀 `/api/v1/`，JWT Bearer 认证，SQLite 零配置启动（可切换 MySQL）。

## 启动

```bash
# 从项目根目录执行
pip install -r backend/requirements.txt
uvicorn backend.app.main:app --host 0.0.0.0 --port 8000 --reload
```

- Swagger UI：`http://localhost:8000/docs`
- ReDoc：`http://localhost:8000/redoc`
- 健康检查：`GET http://localhost:8000/`

## 目录结构

| 目录 | 说明 |
|------|------|
| `app/api/` | 路由层（17 个模块 + `deps.py` 依赖注入） |
| `app/services/` | 业务逻辑（审批、电子签名、库存、统计、审计等） |
| `app/schemas/` | Pydantic 请求/响应模型 |
| `app/models/` | SQLAlchemy ORM 模型 |
| `app/middleware/` | RBAC 权限拦截、审计日志 |
| `app/core/` | 配置、角色常量、JWT / 密码哈希 |
| `app/db/` | 引擎与会话、`schema.py` 幂等补列 |
| `app/utils/` | `excel_export.py` 统一 Excel 导出 |
| `tests/` | pytest 测试套件 |

## 关键约定

1. **路由注册**在 `app/main.py`，新增模块需在此 `include_router`。
2. **`require_role()` 返回 `Depends` 对象**，写法为 `user = require_role(*ROLES)`，不要重复包裹 `Depends()`。
3. **建表靠 `Base.metadata.create_all()`**，不给已有表加列；新增列要同时更新 `app/db/schema.py` 的 `EVOLUTIONARY_COLUMNS` 与 Alembic 迁移。
4. **业务逻辑写在 services 层**，API 层只做参数校验与编排。
5. **签名不可删除**：`esign` 无 delete 端点；3 次密码失败锁定 5 分钟，存于 `esign_lockouts` 表。

## 测试

```bash
py -3 -m pytest backend/tests/ -q
```

当前基线：28 通过 / 1 失败（失败的 `test_device_status_change_request` 引用了不存在的 `current_status` 字段，为既有问题）。

## 相关文档

- [API 参考](../docs/API_REFERENCE.md)
- [架构文档](../docs/ARCHITECTURE.md)
- [开发指南](../docs/DEVELOPMENT.md)
