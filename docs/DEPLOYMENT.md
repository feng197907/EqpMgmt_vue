# DMS 部署指南

> 适用于当前 **FastAPI + Vue 3** 项目（`EqpMgmt_vue-main`）。更新：2026-12-09。

---

## 目录

1. [环境要求](#环境要求)
2. [本地部署](#本地部署)
3. [Linux 生产部署](#linux-生产部署)
4. [Docker 容器部署](#docker-容器部署)
5. [数据库配置](#数据库配置)
6. [systemd 服务管理](#systemd-服务管理)
7. [GitHub Webhook 自动部署](#github-webhook-自动部署)
8. [Nginx 反向代理](#nginx-反向代理)
9. [故障排查](#故障排查)
10. [安全建议](#安全建议)

---

## 环境要求

| 项目 | 最低 | 生产推荐 |
|------|------|----------|
| 操作系统 | Windows 10+ / Linux | Linux (Ubuntu 20.04+ / CentOS 7+) |
| Python | 3.12+ | 3.12+ |
| Node.js | 16+ | 20 LTS（仅构建前端时需要） |
| 内存 | 1GB+ | 2GB+ |
| 数据库 | SQLite（内置） | MySQL 8.0 |
| Web 服务器 | 内置 Uvicorn | Nginx + Uvicorn |

> 后端是 ASGI 应用，使用 **Uvicorn** 运行；旧版 Flask/Gunicorn 命令已不适用。

---

## 本地部署

### Windows 一键启动（推荐）

```bat
start.bat
```

该脚本会：检测 Python/Node → 必要时激活 `.venv` → 清理 8000/5173 端口占用 → 安装前端依赖（如缺）→ 启动 FastAPI（8000）→ 启动 Vite（5173）。

### 手动启动

```bash
# 1. 创建虚拟环境
python -m venv .venv
.venv\Scripts\activate

# 2. 安装后端依赖（项目根目录）
pip install -r backend/requirements.txt

# 3. 配置环境变量（可选）
copy .env.example .env

# 4. 启动后端（终端 1）
uvicorn backend.app.main:app --host 0.0.0.0 --port 8000 --reload

# 5. 启动前端（终端 2）
cd frontend && npm install && npm run dev
```

访问：

| 服务 | 地址 |
|------|------|
| 前端 | http://localhost:5173 |
| 后端 API | http://localhost:8000 |
| Swagger | http://localhost:8000/docs |
| 健康检查 | http://localhost:8000/ |

---

## Linux 生产部署

### 手动部署步骤

```bash
# 1. 创建目录并拉取代码
sudo mkdir -p /data/EqpMgmt_vue-main
cd /data/EqpMgmt_vue-main
git clone <仓库地址> .

# 2. Python 环境与依赖
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r backend/requirements.txt

# 3. 配置环境变量
cp .env.example .env
vim .env    # 修改 SECRET_KEY；如用 MySQL 配置 DATABASE_URL

# 4. 构建前端（构建产物在 frontend/dist）
cd frontend && npm ci && npm run build && cd ..

# 5. 启动后端（先前台测试）
.venv/bin/uvicorn backend.app.main:app --host 127.0.0.1 --port 8000
# 按 Ctrl+C 停止

# 6. 正式后台启动（systemd 示例见下节）
sudo systemctl enable --now dms
```

> 首次启动会自动建表、补齐新增列、创建默认账号（`admin/admin123`、`user/user123`）。**登录后立即修改默认密码。**

### 升级已有部署

```bash
cd /data/EqpMgmt_vue-main
git pull origin main
source .venv/bin/activate && pip install -r backend/requirements.txt
cd frontend && npm ci && npm run build && cd ..
sudo systemctl restart dms
```

重启时 `ensure_evolutionary_columns()` 会自动为旧库补列，无需手工 `ALTER TABLE`。重启还会幂等执行 `repair_misarchived_documents()`，恢复旧归档逻辑误归档的文档。

> 老式 `.doc` 在线预览依赖服务器上的 LibreOffice（`soffice`）；未安装不影响其他功能，`.doc` 会提示下载查看，`.docx` 使用 Python 标准库提取文本无需额外安装。


---

## Docker 容器部署

适合内存有限（≥1.5G）、不方便装 systemd 服务的机器。两个容器：`dms-backend`（uvicorn）+ `dms-frontend`（Nginx 托管 Vue 产物 + 反代 `/api`）。

### 端口策略

前端容器**只绑定宿主机回环** `127.0.0.1:5000`，公网入口复用宿主机已有的 nginx：

```
浏览器 → https://emanage.com (nginx 443) → 127.0.0.1:5000 (dms-frontend) → backend:8000
```

这样不用改宿主机 nginx 配置，也不用在阿里云安全组新开端口。`5000` 是旧 Flask DMS 用过的端口，旧容器停掉后即腾出。

> 若机器上还有旧容器 `dms-app`（host 网络占用 5000），必须先停：`docker stop dms-app`（`restart: unless-stopped` 策略下手动 stop 不会自动拉起）。

### 目录结构

```
/opt/eqpmgmt/
├── docker-compose.yml
├── .env.docker              # SECRET_KEY / DMS_PORT，勿提交
├── Dockerfile.backend
├── backend/  alembic/  alembic.ini  docs/
├── deploy/nginx-dms.conf    # 容器内 nginx 站点配置
└── frontend/Dockerfile + dist/   # dist 是本地构建产物
```

### 部署步骤

```bash
# 1. 服务器内存小，前端在本地构建后上传（不要在服务器 npm run build）
npm run build            # 本地，产物 frontend/dist
# 2. 生成密钥
cp .env.docker.example .env.docker
openssl rand -hex 32     # 填入 SECRET_KEY
# 3. 上传后构建并启动
cd /opt/eqpmgmt
docker compose --env-file .env.docker build
docker compose --env-file .env.docker up -d
docker compose --env-file .env.docker ps      # 两个容器都应 healthy
```

首次启动自动建表、创建默认账号（`admin/admin123`）。数据持久化在命名卷 `dms_data`（SQLite）、`dms_uploads`、`dms_logs`，删除容器不丢数据。

### 常用运维命令

```bash
docker compose --env-file .env.docker logs -f backend    # 跟日志
docker compose --env-file .env.docker restart backend    # 只重启后端
docker compose --env-file .env.docker down               # 停止（保留数据卷）
docker compose --env-file .env.docker up -d --build       # 改代码后重建
docker exec -it dms-backend sh                           # 进容器
```

### 冒烟验证

```bash
curl -k -o /dev/null -w "%{http_code}\n" https://127.0.0.1/ -H "Host: emanage.com"
curl -k -X POST https://127.0.0.1/api/v1/auth/login -H "Host: emanage.com" \
  -H "Content-Type: application/json" \
  -d '{"username":"admin","password":"admin123"}'
```

### 构建注意事项

- `.dockerignore` 里**不要出现中文文件名**，BuildKit 会把路径写进 gRPC header，非 ASCII 直接报 `non-printable ASCII characters` 构建失败。
- `Dockerfile.backend` 里的 `COPY docs /app/docs` 必须用**目录**而非 `docs/使用手册.md`，原因同上。

### git 拉取部署

也支持在服务器上直接拉取 GitHub 并本地构建部署：

```bash
cd /opt/eqpmgmt
bash deploy/deploy-from-git.sh --init   # 首次关联仓库（不覆盖 .env.docker / dist / dms.db）
bash deploy/deploy-from-git.sh          # 日常：fetch → npm ci/build → compose build/up → 健康检查
bash deploy/deploy-from-git.sh <commit> # 回滚到指定 commit
FORCE_DEPLOY=1 bash deploy/deploy-from-git.sh  # 版本未变化也强制重建
```

部署脚本会打印目标版本、**提交信息（commit subject）、提交作者与提交时间**，部署完成时再次显示提交信息；任一步失败自动回滚源码并重建旧镜像。若需在线预览老式 `.doc`，需在运行环境（或后端镜像构建阶段）安装 LibreOffice。


---

## 数据库配置

### 默认 SQLite（零配置）

不设置 `DATABASE_URL` 时使用项目根目录 `dms.db`。首次启动自动创建表与默认账号。

### 切换到 MySQL

```sql
CREATE DATABASE dms_db CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
CREATE USER 'dms_user'@'localhost' IDENTIFIED BY 'your_password';
GRANT ALL PRIVILEGES ON dms_db.* TO 'dms_user'@'localhost';
FLUSH PRIVILEGES;
```

```env
DATABASE_URL=mysql+pymysql://dms_user:your_password@127.0.0.1:3306/dms_db
SECRET_KEY=your-random-secret-string-here
```

### 环境变量完整列表（见 `.env.example`）

| 变量 | 默认值 | 说明 |
|------|--------|------|
| `DATABASE_URL` | `sqlite:///./dms.db` | SQLAlchemy 数据库 URL |
| `SECRET_KEY` | `replace-this-with-a-random-secret` | JWT 签名密钥，生产务必修改 |
| `JWT_ALGORITHM` | `HS256` | 签名算法 |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | `60` | Access Token 有效期 |
| `REFRESH_TOKEN_EXPIRE_MINUTES` | `10080` | Refresh Token 有效期（7 天） |

连接池相关参数（`DB_POOL_SIZE`、`DB_MAX_OVERFLOW`、`DB_POOL_RECYCLE`、`DB_POOL_PRE_PING`）可在 `config.py` 中确认。

---

## systemd 服务管理

当前仓库未内置 `deploy/` 目录，以下为可直接使用的示例单元文件（保存为 `/etc/systemd/system/dms.service`）：

```ini
[Unit]
Description=DMS FastAPI Backend
After=network.target

[Service]
Type=simple
User=www-data
WorkingDirectory=/data/EqpMgmt_vue-main
Environment=PATH=/data/EqpMgmt_vue-main/.venv/bin
ExecStart=/data/EqpMgmt_vue-main/.venv/bin/uvicorn backend.app.main:app --host 127.0.0.1 --port 8000 --workers 2
Restart=always

[Install]
WantedBy=multi-user.target
```

```bash
sudo systemctl daemon-reload
sudo systemctl enable --now dms
sudo systemctl status dms
sudo journalctl -u dms -f
```

---

## GitHub Webhook 自动部署

> ⚠️ 旧 Flask 仓库使用 `webhook_server.py`（端口 5001）+ `webhook-deploy.sh` 自动部署。**当前 `EqpMgmt_vue-main` 仓库不包含这些脚本**。如需自动部署，需自行移植，核心流程如下：

```
git push → GitHub Webhook → 服务器 5001 端口验证签名
        → git pull → pip install -r backend/requirements.txt
        → cd frontend && npm ci && npm run build
        → systemctl restart dms
```

Webhook Secret 写入 `.env` 的 `WEBHOOK_SECRET`，GitHub 端 Payload URL 填 `http://服务器IP:5001/webhook`，事件选 `push`。按团队分工约定，服务器上的 pull / 构建 / 重启操作由运维人员手动执行。

---

## Nginx 反向代理

前端为 SPA，由 Nginx 直接提供 `frontend/dist` 静态文件，API 反向代理到 Uvicorn：

```nginx
server {
    listen 80;
    server_name your-domain.com;
    client_max_body_size 50M;

    # 前端静态文件
    location / {
        root /data/EqpMgmt_vue-main/frontend/dist;
        try_files $uri $uri/ /index.html;   # Vue Router history 模式必须
    }

    # 后端 API
    location /api/ {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }

    # 上传文件（如上传目录在 uploads/）
    location /uploads/ {
        alias /data/EqpMgmt_vue-main/uploads/;
    }
}
```

启用 HTTPS：

```bash
sudo apt install certbot python3-certbot-nginx
sudo certbot --nginx -d your-domain.com
```

> 注意：后端 CORS 允许源为 `localhost:5173` / `127.0.0.1:5173` / `localhost:3000`。同源部署（Nginx 同时托管前后端）不依赖 CORS；若前端单独域名部署，需在 `backend/app/main.py` 的 `allow_origins` 中补充域名。

---

## 故障排查

### 服务无法启动

```bash
# 1. 检查端口
lsof -i :8000
netstat -tlnp | grep 8000

# 2. 查看日志
tail -100 logs/error.log
sudo journalctl -u dms -n 50

# 3. 前台启动看报错
cd /data/EqpMgmt_vue-main && .venv/bin/uvicorn backend.app.main:app --host 127.0.0.1 --port 8000
```

### 数据库报错 `no such column`

旧库缺新增列。确认后端已重启（启动时 `ensure_evolutionary_columns()` 补列）；若是全新字段，检查 `backend/app/db/schema.py` 的 `EVOLUTIONARY_COLUMNS` 是否已登记。

### 用户手册页显示"渲染失败"

安装缺失依赖：`pip install markdown`。

### 前端空白 / 404

- 确认 `npm run build` 已执行且 Nginx `root` 指向 `frontend/dist`
- Vue Router 使用 history 模式，Nginx 必须配置 `try_files $uri $uri/ /index.html`
- 浏览器控制台查看 JS 错误（后端 `POST /api/v1/log/js-error` 会记录）

### 数据库连接失败

```bash
mysql -h 127.0.0.1 -u dms_user -p dms_db
grep DATABASE_URL .env
```

### 登录返回 401

确认 `SECRET_KEY` 未被随意更换（会导致旧令牌失效）；默认账号首次登录需改密。

---

## 安全建议

1. **修改默认密码**：部署后立即修改 `admin` / `user` 默认密码
2. **生产密钥**：`.env` 中 `SECRET_KEY` 改为随机字符串
3. **防火墙**：只开放 80/443；8000 端口仅监听 `127.0.0.1`
4. **HTTPS**：生产环境启用 SSL/TLS
5. **定期备份**：备份 `dms.db`（或 MySQL）与 `uploads/` 目录
6. **日志轮转**：`logs/app.log`、`logs/error.log` 已内置 RotatingFileHandler（10MB×5 / 5MB×3）
7. **导出留痕**：审计日志导出会写入审计表，勿删除审计数据

---

*相关阅读：[开发指南](./DEVELOPMENT.md) · [架构文档](./ARCHITECTURE.md) · [API 参考](./API_REFERENCE.md)。*
