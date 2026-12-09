#!/usr/bin/env bash
# DMS 服务器端部署 / 更新脚本
#
# 用法（在项目根目录）：
#   ./deploy/deploy.sh           # 构建并启动
#   ./deploy/deploy.sh update    # 拉取新代码后重建并滚动重启
#   ./deploy/deploy.sh logs      # 查看日志
#   ./deploy/deploy.sh down      # 停止（保留数据卷）
#   ./deploy/deploy.sh status    # 查看状态
set -euo pipefail

cd "$(dirname "$0")/.."

COMPOSE="docker compose -f docker-compose.yml --env-file .env.docker"
PORT="$(grep -E '^DMS_PORT=' .env.docker 2>/dev/null | cut -d= -f2 || true)"
PORT="${PORT:-5000}"

require_env() {
  if [ ! -f .env.docker ]; then
    echo "[ERROR] 缺少 .env.docker"
    echo "        cp .env.docker.example .env.docker 然后修改 SECRET_KEY"
    exit 1
  fi
  if grep -q '^SECRET_KEY=change-me' .env.docker; then
    echo "[ERROR] .env.docker 里的 SECRET_KEY 仍是默认值，请先生成："
    echo "        openssl rand -hex 32"
    exit 1
  fi
}

case "${1:-up}" in
  up)
    require_env
    echo "==> 构建镜像"
    $COMPOSE build
    echo "==> 启动容器"
    $COMPOSE up -d
    echo "==> 等待健康检查"
    for i in $(seq 1 30); do
      if curl -fsS "http://127.0.0.1:${PORT}/" >/dev/null 2>&1; then
        echo "==> 服务已就绪"
        break
      fi
      sleep 2
      [ "$i" -eq 30 ] && echo "[WARN] 健康检查超时，请查看日志：$COMPOSE logs"
    done
    $COMPOSE ps
    echo ""
    echo "容器内监听： http://127.0.0.1:${PORT}（仅回环）"
    echo "公网访问：   https://<你的域名>/  由宿主机 nginx 反代到 ${PORT}"
    ;;
  update)
    require_env
    echo "==> 重新构建"
    $COMPOSE build
    echo "==> 滚动重启"
    $COMPOSE up -d
    $COMPOSE ps
    ;;
  logs)
    $COMPOSE logs -f --tail=100
    ;;
  down)
    require_env
    $COMPOSE down
    echo "==> 已停止（数据卷 dms_data / dms_uploads 保留）"
    ;;
  status)
    require_env
    $COMPOSE ps
    ;;
  *)
    echo "未知参数：$1"
    echo "可用：up | update | logs | down | status"
    exit 1
    ;;
esac
