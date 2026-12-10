#!/usr/bin/env bash
# =========================================================
# DMS 前端发布（服务器端执行体）
#   由 deploy/push-frontend.ps1 调用；也可手动执行：
#     bash deploy-frontend.sh [安装包路径]     默认 ./dist.tgz
#
# 做的事：
#   1. 校验安装包（缺 dist/index.html 就中止，防止把站点弄坏）
#   2. 解包到临时目录，再原子替换 frontend/dist（旧版留 dist.prev）
#   3. docker compose build frontend && up -d frontend
#   4. 健康检查 + 校验容器内 index.html 的 hash
#   5. 构建失败自动回滚 dist.prev
# =========================================================
set -euo pipefail

# ── 定位项目根（脚本可能在根目录，也可能在 deploy/ 下） ──
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
if [ -f "$SCRIPT_DIR/docker-compose.yml" ]; then
  ROOT="$SCRIPT_DIR"
else
  ROOT="$(dirname "$SCRIPT_DIR")"
fi
cd "$ROOT"

log() { printf '\033[1;34m==>\033[0m %s\n' "$*"; }
die() { printf '\033[1;31m[ERROR]\033[0m %s\n' "$*" >&2; exit 1; }

# ── 参数与前置检查 ────────────────────────────────────────
PKG="${1:-$ROOT/dist.tgz}"
case "$PKG" in
  /*) ;;
  *) PKG="$ROOT/$PKG" ;;
esac

log "项目根：$ROOT"
[ -f "$PKG" ] || die "找不到安装包：$PKG（请先在本机执行 deploy/push-frontend.ps1）"
[ -f .env.docker ] || die "缺少 .env.docker（compose 的 SECRET_KEY 必需），请先按 README 创建"
command -v docker >/dev/null 2>&1 || die "未安装 docker"

COMPOSE=(docker compose -f docker-compose.yml --env-file .env.docker)
PORT="$(grep -E '^DMS_PORT=' .env.docker 2>/dev/null | cut -d= -f2 || true)"
PORT="${PORT:-5000}"

# ── 解包到临时目录并校验 ──────────────────────────────────
TMP="$(mktemp -d "$ROOT/.dist-tmp.XXXXXX")"
cleanup_tmp() { rm -rf "$TMP"; }
trap cleanup_tmp EXIT

log "解包 $(basename "$PKG")"
tar -xzf "$PKG" -C "$TMP"
[ -f "$TMP/dist/index.html" ] || die "包内缺少 dist/index.html，拒绝替换（避免把站点弄坏）"

NEW_HASH="$(grep -o 'assets/index-[A-Za-z0-9_-]*\.js' "$TMP/dist/index.html" | head -1 || true)"
[ -n "$NEW_HASH" ] || log "[WARN] 未从 index.html 识别到 assets/index-*.js，仍继续"
log "新产物：${NEW_HASH:-未识别}"

# ── 替换 frontend/dist（旧版先留着，失败可回滚） ──────────
rollback() {
  printf '\033[1;31m[ROLLBACK]\033[0m 构建/启动失败，还原上一版 dist\n' >&2
  rm -rf frontend/dist
  if [ -d frontend/dist.prev ]; then
    mv frontend/dist.prev frontend/dist
    printf '\033[1;33m[ROLLBACK]\033[0m 已还原，站点仍是旧版本\n' >&2
  fi
}
trap 'rollback' ERR

rm -rf frontend/dist.prev
if [ -d frontend/dist ]; then
  mv frontend/dist frontend/dist.prev
fi
mv "$TMP/dist" frontend/dist
log "已替换 frontend/dist"

# ── 构建并重启前端 ────────────────────────────────────────
log "构建前端镜像（仅 COPY 产物，通常十几秒）"
"${COMPOSE[@]}" build frontend

log "重启前端容器"
"${COMPOSE[@]}" up -d frontend

# ── 健康检查 ─────────────────────────────────────────────
log "健康检查 http://127.0.0.1:${PORT}/"
READY=0
for _ in $(seq 1 20); do
  if curl -fsS "http://127.0.0.1:${PORT}/" >/dev/null 2>&1; then
    READY=1
    break
  fi
  sleep 1
done

if [ "$READY" -eq 1 ]; then
  log "站点已就绪"
else
  printf '\033[1;33m[WARN]\033[0m 20 秒内未就绪，查看日志：%s logs --tail=50 frontend\n' "${COMPOSE[*]}"
fi

# ── 校验容器内版本 ───────────────────────────────────────
IN_HASH="$("${COMPOSE[@]}" exec -T frontend \
  grep -o 'assets/index-[A-Za-z0-9_-]*\.js' /usr/share/nginx/html/index.html 2>/dev/null | head -1 || true)"
log "容器内版本：${IN_HASH:-读取失败}"

if [ -n "$NEW_HASH" ] && [ -n "$IN_HASH" ] && [ "$NEW_HASH" != "$IN_HASH" ]; then
  printf '\033[1;33m[WARN]\033[0m 容器内版本与新产物不一致，可能构建缓存未刷新，请再执行一次\n'
fi

# ── 成功：清理备份与安装包 ───────────────────────────────
trap - ERR
rm -rf frontend/dist.prev
case "$PKG" in
  "$ROOT"/*) rm -f "$PKG" ;;                      # 自己上传的包，发完就删
  *)         log "保留外部安装包：$PKG" ;;
esac

echo
printf '\033[1;32m✅ 发布完成\033[0m  浏览器请强刷：Ctrl/Cmd+Shift+R\n'
