#!/usr/bin/env bash
# =========================================================
# DMS 从 GitHub 拉取源码并在服务器本地构建部署（服务器端执行体）
#
# 用法：
#   bash deploy/deploy-from-git.sh              # 拉取 origin/main 并部署
#   bash deploy/deploy-from-git.sh <commit|tag> # 部署指定版本（回滚用）
#   bash deploy/deploy-from-git.sh --init       # 首次：把部署目录初始化为 git 仓库
#
# 前置：
#   1. 服务器能访问 GitHub（git ls-remote 通）
#   2. 已安装 git、nodejs、npm（Alibaba Cloud Linux 4: dnf install -y git nodejs）
#   3. .env.docker 已存在（含 SECRET_KEY 等；该文件在 .gitignore，不会被 git 覆盖）
#
# 流程：fetch → 校验 → checkout → npm ci + build → compose build/up → 健康检查 + hash 校验
# 任一步失败自动回滚到上一版 commit（源码 + 镜像），数据库/上传文件不受影响。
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
warn() { printf '\033[1;33m[WARN]\033[0m %s\n' "$*" >&2; }

REMOTE="${GIT_REMOTE:-https://github.com/feng197907/EqpMgmt_vue.git}"
BRANCH="${GIT_BRANCH:-main}"

command -v git >/dev/null 2>&1 || die "未安装 git：dnf install -y git"
command -v docker >/dev/null 2>&1 || die "未安装 docker"
[ -f .env.docker ] || die "缺少 .env.docker（compose 的 SECRET_KEY 必需）"

COMPOSE=(docker compose -f docker-compose.yml --env-file .env.docker)
PORT="$(grep -E '^DMS_PORT=' .env.docker 2>/dev/null | cut -d= -f2 || true)"
PORT="${PORT:-5000}"

# ── 首次初始化：把当前部署目录变成 git 仓库 ──────────────
if [ "${1:-}" = "--init" ]; then
  log "初始化 git 仓库"
  if [ -d .git ]; then
    log "已是 git 仓库，跳过 init（当前 HEAD: $(git rev-parse --short HEAD 2>/dev/null || echo none)）"
  else
    git init -q
    git remote remove origin 2>/dev/null || true
    git remote add origin "$REMOTE"
    git fetch --depth=1 origin "$BRANCH"
    # 让 git 认领工作区：把本地文件先 add，再软重置到远程，避免误判为"本地改动"
    # 对 .env.docker / dist / dms.db 等 gitignore 文件无影响
    git add -A
    git -c user.email=deploy@localhost -c user.name=deploy \
      commit -q -m "baseline: snapshot before git-based deploy" 2>/dev/null || true
    git reset --hard "origin/$BRANCH"
    log "初始化完成，HEAD: $(git rev-parse --short HEAD)"
  fi
  echo "接下来安装 Node：dnf install -y nodejs npm（若未装），然后运行：bash deploy/deploy-from-git.sh"
  exit 0
fi

[ -d .git ] || die "当前目录不是 git 仓库，请先运行：bash deploy/deploy-from-git.sh --init"
command -v node >/dev/null 2>&1 || die "未安装 node，请先：dnf install -y nodejs npm"
command -v npm >/dev/null 2>&1 || die "未安装 npm，请先：dnf install -y nodejs npm"

# ── 记录当前版本，失败时回滚 ──────────────────────────────
OLD_COMMIT="$(git rev-parse HEAD)"
log "当前版本：${OLD_COMMIT:0:7}"

TARGET="${1:-origin/$BRANCH}"
log "拉取远程仓库"
git fetch --depth=50 origin "$BRANCH"
NEW_COMMIT="$(git rev-parse "$TARGET")"
log "目标版本：${NEW_COMMIT:0:7}"

if [ "$OLD_COMMIT" = "$NEW_COMMIT" ] && [ "${FORCE_DEPLOY:-0}" != "1" ]; then
  log "版本未变化，跳过部署（强制部署用 FORCE_DEPLOY=1）"
  exit 0
fi

rollback() {
  printf '\033[1;31m[ROLLBACK]\033[0m 部署失败，回滚源码到 %s\n' "${OLD_COMMIT:0:7}" >&2
  git reset --hard "$OLD_COMMIT" >/dev/null 2>&1 || true
  "${COMPOSE[@]}" build backend frontend >/dev/null 2>&1 || true
  "${COMPOSE[@]}" up -d >/dev/null 2>&1 || true
  printf '\033[1;33m[ROLLBACK]\033[0m 已尝试恢复旧版镜像，请检查 docker compose ps\n' >&2
}
trap 'rollback' ERR

# ── 切换源码 ──────────────────────────────────────────────
git checkout -q "$NEW_COMMIT"
log "源码已切换到 ${NEW_COMMIT:0:7}"

# ── 安装依赖并构建前端 ────────────────────────────────────
log "安装前端依赖（npm ci）"
(cd frontend && npm ci --no-audit --no-fund)

log "构建前端产物（npm run build）"
(cd frontend && npm run build)

NEW_HASH="$(grep -o 'assets/index-[A-Za-z0-9_-]*\.js' frontend/dist/index.html | head -1 || true)"
[ -n "$NEW_HASH" ] || die "未从 dist/index.html 识别到 assets/index-*.js"
log "新产物：$NEW_HASH"

# ── 重建并启动容器 ────────────────────────────────────────
log "重建后端与前端镜像"
"${COMPOSE[@]}" build backend frontend
log "启动容器"
"${COMPOSE[@]}" up -d

# ── 健康检查 ──────────────────────────────────────────────
log "健康检查 http://127.0.0.1:${PORT}/"
READY=0
for _ in $(seq 1 30); do
  if curl -fsS "http://127.0.0.1:${PORT}/" >/dev/null 2>&1; then READY=1; break; fi
  sleep 1
done
[ "$READY" -eq 1 ] || die "30 秒内站点未就绪，查看：docker compose -f docker-compose.yml --env-file .env.docker logs --tail=50"
log "站点已就绪"

# ── 校验容器内版本 ────────────────────────────────────────
IN_HASH="$("${COMPOSE[@]}" exec -T frontend \
  grep -o 'assets/index-[A-Za-z0-9_-]*\.js' /usr/share/nginx/html/index.html 2>/dev/null | head -1 || true)"
log "容器内版本：${IN_HASH:-读取失败}"
if [ -n "$IN_HASH" ] && [ "$NEW_HASH" != "$IN_HASH" ]; then
  die "容器内版本与新产物不一致（$IN_HASH vs $NEW_HASH），请检查构建缓存"
fi

trap - ERR
echo
printf '\033[1;32m✅ 部署完成\033[0m  版本 %s  产物 %s\n' "${NEW_COMMIT:0:7}" "$NEW_HASH"
printf '浏览器强刷：Ctrl/Cmd+Shift+R\n'
