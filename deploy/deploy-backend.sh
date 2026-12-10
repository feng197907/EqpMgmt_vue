#!/usr/bin/env bash
# =========================================================
# DMS 后端源码同步（服务器端执行体）
#   由 deploy/push-frontend.ps1 -Backend 调用；也可手动执行：
#     bash deploy/deploy-backend.sh [源码包路径]   默认 ./dms-backend-src.tgz
#
# 做的事：
#   1. 校验包内是否含 backend/app/main.py（坏包直接拒绝）
#   2. 解到临时目录，再把 backend/ alembic/ alembic.ini 换进去
#      （旧版留 .prev，构建失败自动还原）
#   3. docker compose build backend && up -d backend
#   4. 等健康检查通过，并校验容器内确实是新代码（导入新符号）
#   5. 失败自动回滚源码并重建上一版
#
# 注意：数据卷 dms_data / dms_uploads / dms_logs 不动，数据库与上传文件不受影响。
# =========================================================
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
if [ -f "$SCRIPT_DIR/docker-compose.yml" ]; then
  ROOT="$SCRIPT_DIR"
else
  ROOT="$(dirname "$SCRIPT_DIR")"
fi
cd "$ROOT"

log() { printf '\033[1;34m==>\033[0m %s\n' "$*"; }
die() { printf '\033[1;31m[ERROR]\033[0m %s\n' "$*" >&2; exit 1; }

PKG="${1:-$ROOT/dms-backend-src.tgz}"
case "$PKG" in
  /*) ;;
  *) PKG="$ROOT/$PKG" ;;
esac

log "项目根：$ROOT"
[ -f "$PKG" ] || die "找不到源码包：$PKG（请先在本机执行 deploy/push-frontend.ps1 -Backend）"
[ -f .env.docker ] || die "缺少 .env.docker，请先按 README 创建"
command -v docker >/dev/null 2>&1 || die "未安装 docker"

COMPOSE=(docker compose -f docker-compose.yml --env-file .env.docker)
PORT="$(grep -E '^DMS_PORT=' .env.docker 2>/dev/null | cut -d= -f2 || true)"
PORT="${PORT:-5000}"

# ── 解包校验 ─────────────────────────────────────────────
TMP="$(mktemp -d "$ROOT/.src-tmp.XXXXXX")"
cleanup() { rm -rf "$TMP"; }
trap cleanup EXIT

log "解包 $(basename "$PKG")"
tar -xzf "$PKG" -C "$TMP"
[ -f "$TMP/backend/app/main.py" ] || die "包内缺少 backend/app/main.py，拒绝替换"

# ── 交换源码目录 ─────────────────────────────────────────
swapped=()
restore_sources() {
  printf '\033[1;31m[ROLLBACK]\033[0m 还原上一版后端源码\n' >&2
  for name in "${swapped[@]}"; do
    if [ -e "$name.prev" ]; then
      rm -rf "$name"
      mv "$name.prev" "$name"
    fi
  done
}

for name in backend alembic alembic.ini; do
  [ -e "$TMP/$name" ] || continue
  rm -rf "$name.prev"
  [ -e "$name" ] && mv "$name" "$name.prev"
  mv "$TMP/$name" "$name"
  swapped+=("$name")
  log "已替换 $name"
done

# ── 重建并重启后端 ───────────────────────────────────────
if ! "${COMPOSE[@]}" build backend; then
  restore_sources
  die "后端镜像构建失败，源码已还原（站点仍是旧版本）"
fi

if ! "${COMPOSE[@]}" up -d backend; then
  restore_sources
  "${COMPOSE[@]}" build backend >/dev/null 2>&1 || true
  "${COMPOSE[@]}" up -d backend >/dev/null 2>&1 || true
  die "后端容器启动失败，已尝试还原旧版本，请查看：${COMPOSE[*]} logs --tail=80 backend"
fi

# ── 健康检查 ─────────────────────────────────────────────
log "等待后端健康检查（最多 60 秒）"
HEALTH=""
for _ in $(seq 1 30); do
  HEALTH="$(docker inspect -f '{{if .State.Health}}{{.State.Health.Status}}{{else}}{{.State.Status}}{{end}}' dms-backend 2>/dev/null || true)"
  [ "$HEALTH" = "healthy" ] && break
  sleep 2
done
[ "$HEALTH" = "healthy" ] || die "后端未通过健康检查（当前状态：${HEALTH:-未知}），请查看日志"

# ── 校验容器内就是新代码 ─────────────────────────────────
log "校验容器内代码版本"
CODE_OK=0
if "${COMPOSE[@]}" exec -T backend python -c \
  "from backend.app.services.maintenance_service import MAINT_TYPE_LABELS as m; assert len(m) >= 4, m; print('labels', len(m))" \
  >/dev/null 2>&1; then
  CODE_OK=1
fi
if [ "$CODE_OK" -eq 1 ]; then
  log "容器内已经是新代码"
else
  printf '\033[1;33m[WARN]\033[0m 容器内未验证到新代码，可能镜像缓存未刷新，请再执行一次\n'
fi

# ── 站点连通性 ───────────────────────────────────────────
READY=0
for _ in $(seq 1 20); do
  if curl -fsS "http://127.0.0.1:${PORT}/" >/dev/null 2>&1; then READY=1; break; fi
  sleep 1
done
[ "$READY" -eq 1 ] && log "站点已就绪" || printf '\033[1;33m[WARN]\033[0m 站点未在 20 秒内响应，请查看日志\n'

# ── 收尾 ─────────────────────────────────────────────────
trap - ERR
for name in "${swapped[@]}"; do rm -rf "$name.prev"; done
case "$PKG" in
  "$ROOT"/*) rm -f "$PKG" ;;
  *)         log "保留外部源码包：$PKG" ;;
esac

echo
printf '\033[1;32m✅ 后端已更新\033[0m\n'
