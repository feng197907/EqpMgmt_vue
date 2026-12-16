#!/usr/bin/env bash
# =========================================================
# DMS 从 GitHub 拉取源码并在服务器本地构建部署（服务器端执行体）
#
# 用法：
#   bash deploy/deploy-from-git.sh              # 拉取 origin/main 并部署
#   bash deploy/deploy-from-git.sh <commit|tag> # 部署指定版本（回滚用）
#   bash deploy/deploy-from-git.sh --init       # 首次/修复：把部署目录关联到 git
#
# 前置：
#   1. 服务器能访问 GitHub（git ls-remote 通）
#   2. 已安装 git、nodejs、npm（Alibaba Cloud Linux 4: dnf install -y git nodejs npm）
#   3. .env.docker 已存在（含 SECRET_KEY；该文件在 .gitignore，不会被 git 覆盖）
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

# 拉取远程，带重试（GitHub 偶发抖动）；结果放在 FETCH_HEAD，不依赖 origin/<branch> 引用
fetch_remote() {
  local ok=0
  for i in 1 2 3; do
    if git fetch --depth=50 origin "$BRANCH"; then ok=1; break; fi
    warn "第 $i 次 fetch 失败，重试中（$BRANCH）"
    sleep 3
  done
  [ "$ok" -eq 1 ] || die "git fetch 连续 3 次失败，请检查服务器能否访问 GitHub：git ls-remote $REMOTE HEAD"
  git rev-parse FETCH_HEAD
}

# 判断 HEAD 是否指向一个有效提交（半初始化仓库 HEAD 存在但无对象）
valid_head() { git rev-parse --verify -q HEAD >/dev/null 2>&1; }

# ── 初始化 / 修复：关联远程并把工作区对齐到远程版本 ──────
if [ "${1:-}" = "--init" ]; then
  log "检查 git 仓库状态"
  if ! git rev-parse --git-dir >/dev/null 2>&1; then
    log "创建 git 仓库"
    git init -q
  else
    log "已有 .git（HEAD: $(git rev-parse --short HEAD 2>/dev/null || echo 无效)）"
  fi

  # 修正 remote（半初始化时可能只有 URL 没引用）
  if git remote get-url origin >/dev/null 2>&1; then
    cur="$(git remote get-url origin)"
    [ "$cur" = "$REMOTE" ] || { git remote set-url origin "$REMOTE"; log "已修正 remote URL"; }
  else
    git remote add origin "$REMOTE"
    log "已添加 remote origin"
  fi

  log "拉取远程版本"
  REMOTE_HEAD="$(fetch_remote)"
  log "远程版本：${REMOTE_HEAD:0:7}"

  if valid_head; then
    local_head="$(git rev-parse HEAD)"
    if [ "$local_head" = "$REMOTE_HEAD" ]; then
      log "已是远程版本，无需重置"
    else
      # 已有有效 HEAD：保留本地未跟踪文件（.env.docker/dist/数据库卷），重置到远程
      git reset --hard "$REMOTE_HEAD"
      log "已重置到远程版本 ${REMOTE_HEAD:0:7}"
    fi
  else
    # 半初始化（无有效 HEAD）：把当前工作区文件先做成 baseline，再对齐远程。
    # gitignore 文件（.env.docker / frontend/dist / dms.db）不会被 add，保持原样。
    log "仓库无有效 HEAD，建立基线并对齐远程"
    git add -A
    git -c user.email=deploy@localhost -c user.name=deploy \
      commit -q -m "baseline: snapshot before git-based deploy" 2>/dev/null || true
    git reset --hard "$REMOTE_HEAD"
    log "初始化完成，HEAD: $(git rev-parse --short HEAD)"
  fi

  echo "接下来安装 Node：dnf install -y nodejs npm（若未装），然后运行：bash deploy/deploy-from-git.sh"
  exit 0
fi

[ -d .git ] || die "当前目录不是 git 仓库，请先运行：bash deploy/deploy-from-git.sh --init"
command -v node >/dev/null 2>&1 || die "未安装 node，请先：dnf install -y nodejs npm"
command -v npm >/dev/null 2>&1 || die "未安装 npm，请先：dnf install -y nodejs npm"

# 没有有效 HEAD（半初始化）时，自动补做一次初始化，避免卡死
if ! valid_head; then
  warn "检测到仓库无有效 HEAD，自动执行初始化"
  bash "$0" --init
fi

# ── 记录当前版本，失败时回滚 ──────────────────────────────
OLD_COMMIT="$(git rev-parse HEAD)"
log "当前版本：${OLD_COMMIT:0:7}"

TARGET="${1:-}"
log "拉取远程仓库"
REMOTE_HEAD="$(fetch_remote)"
if [ -n "$TARGET" ] && [ "$TARGET" != "--init" ]; then
  NEW_COMMIT="$(git rev-parse "$TARGET" 2>/dev/null || echo "$REMOTE_HEAD")"
else
  NEW_COMMIT="$REMOTE_HEAD"
fi
log "目标版本：${NEW_COMMIT:0:7}"
log "提交信息：$(git log -1 --pretty=format:'%s' "$NEW_COMMIT")"
log "提交作者：$(git log -1 --pretty=format:'%an' "$NEW_COMMIT")  提交时间：$(git log -1 --pretty=format:'%ad' --date=format:'%Y-%m-%d %H:%M:%S' "$NEW_COMMIT")"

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
printf '提交信息：%s\n' "$(git log -1 --pretty=format:'%s' "$NEW_COMMIT")"
printf '浏览器强刷：Ctrl/Cmd+Shift+R\n'
