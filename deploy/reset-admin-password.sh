#!/usr/bin/env bash
# ─────────────────────────────────────────────────────────────────────────────
# 管理员密码重置（服务器端兜底）
#
# 适用场景：唯一的管理员忘记密码，无法登录系统去处理「密码重置申请」。
# 该脚本直接调用后端容器内的命令行工具改数据库，不需要任何账号登录。
#
# 用法（在项目根目录 /opt/eqpmgmt 下执行）：
#   bash deploy/reset-admin-password.sh                      # 重置 admin，自动生成强密码
#   bash deploy/reset-admin-password.sh --password 'Abc12345' # 指定新密码
#   bash deploy/reset-admin-password.sh --list-admins         # 先看看还有哪些管理员
#   bash deploy/reset-admin-password.sh --username ops --create  # 新建一个管理员
#
# 注意：重置后首次登录会被强制修改密码。
# ─────────────────────────────────────────────────────────────────────────────
set -euo pipefail

cd "$(dirname "$0")/.."

if [ ! -f .env.docker ]; then
  echo "[错误] 未找到 .env.docker，请在项目根目录执行本脚本。" >&2
  echo "       若文件丢失：cp .env.docker.example .env.docker 并填写 SECRET_KEY。" >&2
  exit 1
fi

# 后端容器必须处于运行状态，否则无法在容器内执行
if [ "$(docker inspect -f '{{.State.Running}}' dms-backend 2>/dev/null || echo false)" != "true" ]; then
  echo "[错误] dms-backend 容器未运行，请先启动服务：" >&2
  echo "       docker compose --env-file .env.docker up -d" >&2
  exit 1
fi

exec docker compose --env-file .env.docker exec -T backend \
  python -m backend.app.cli.reset_password "$@"
