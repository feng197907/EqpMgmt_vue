<#
.SYNOPSIS
  DMS 前端一键发布：本地构建 → 打包 → 上传 → 服务器替换 dist → 重建镜像 → 校验

.DESCRIPTION
  一条命令跑完整条链路，服务器端细节由 deploy-frontend.sh 负责
  （解包校验、原子替换、回滚、健康检查、版本比对）。

.EXAMPLE
  .\deploy\push-frontend.ps1
  构建并使用默认服务器（101.201.48.64:/opt/eqpmgmt）发布

.EXAMPLE
  .\deploy\push-frontend.ps1 -SkipBuild
  不重新构建，直接上传现有 frontend/dist

.EXAMPLE
  .\deploy\push-frontend.ps1 -DryRun
  只构建 + 打包，不上传（检查产物是否正常）

.EXAMPLE
  .\deploy\push-frontend.ps1 -Backend
  同时同步后端源码并重建 backend 容器（改了 Python 代码时用）

.EXAMPLE
  .\deploy\push-frontend.ps1 -HostName 1.2.3.4 -SshUser root -RemoteDir /opt/eqpmgmt
#>
[CmdletBinding()]
param(
  [string]$HostName = "101.201.48.64",
  [string]$SshUser = "root",
  [string]$RemoteDir = "/opt/eqpmgmt",
  [switch]$SkipBuild,
  [switch]$Backend,
  [switch]$DryRun
)

$ErrorActionPreference = "Stop"

$root     = Split-Path -Parent $PSScriptRoot
$frontend = Join-Path $root "frontend"
$dist     = Join-Path $frontend "dist"
$pkg      = Join-Path $env:TEMP "dms-dist.tgz"
$remote   = "${SshUser}@${HostName}"

function Step([string]$msg) { Write-Host "==> $msg" -ForegroundColor Cyan }
function Fail([string]$msg) { Write-Host "[ERROR] $msg" -ForegroundColor Red; exit 1 }

# ── 1. 本地构建 ───────────────────────────────────────────
if (-not $SkipBuild) {
  if (-not (Test-Path (Join-Path $frontend "node_modules"))) {
    Fail "缺少 frontend/node_modules，请先执行：cd frontend; npm install"
  }
  Step "本地构建前端（npm run build）"
  Push-Location $frontend
  try {
    & npm run build
    if ($LASTEXITCODE -ne 0) { throw "npm run build 失败（exit $LASTEXITCODE）" }
  } finally {
    Pop-Location
  }
} else {
  Step "跳过构建，使用现有 frontend/dist"
}

$indexHtml = Join-Path $dist "index.html"
if (-not (Test-Path $indexHtml)) { Fail "找不到 frontend/dist/index.html，构建未产出" }

# ── 2. 读取构建版本 ──────────────────────────────────────
$html = Get-Content $indexHtml -Raw
$hash = [regex]::Match($html, 'assets/(index-[A-Za-z0-9_-]+\.js)').Groups[1].Value
if (-not $hash) { Fail "无法从 index.html 识别 assets/index-*.js" }
Step "构建产物：$hash"

# ── 3. 打包 ──────────────────────────────────────────────
if (Test-Path $pkg) { Remove-Item $pkg -Force }
Step "打包 → $pkg"
& tar -czf $pkg -C $frontend dist
if ($LASTEXITCODE -ne 0) { Fail "tar 打包失败（exit $LASTEXITCODE）" }
$sizeMB = [math]::Round((Get-Item $pkg).Length / 1MB, 1)
Step "包大小：${sizeMB} MB"

# 后端源码包（仅 -Backend 时）
$srcPkg = Join-Path $env:TEMP "dms-backend-src.tgz"
if ($Backend) {
  if (Test-Path $srcPkg) { Remove-Item $srcPkg -Force }
  Step "打包后端源码 → $srcPkg"
  & tar -czf $srcPkg -C $root --exclude=__pycache__ --exclude=*.pyc backend alembic alembic.ini
  if ($LASTEXITCODE -ne 0) { Fail "后端源码打包失败（exit $LASTEXITCODE）" }
  $srcMB = [math]::Round((Get-Item $srcPkg).Length / 1MB, 1)
  Step "源码包大小：${srcMB} MB"
}

if ($DryRun) {
  Step "DryRun 模式，跳过上传。包保留在：$pkg"
  return
}

# ── 4. 上传（执行体进 deploy/，安装包放项目根） ──────────
$sh = Join-Path $PSScriptRoot "deploy-frontend.sh"
$shBackend = Join-Path $PSScriptRoot "deploy-backend.sh"
if (-not (Test-Path $sh)) { Fail "缺少 deploy/deploy-frontend.sh" }
if ($Backend -and -not (Test-Path $shBackend)) { Fail "缺少 deploy/deploy-backend.sh" }

Step "上传到 ${remote}:${RemoteDir}"
& scp $sh "${remote}:${RemoteDir}/deploy/"
if ($LASTEXITCODE -ne 0) { Fail "scp 上传执行体失败（检查网络、密码、${RemoteDir}/deploy 是否存在）" }

if ($Backend) {
  & scp $shBackend "${remote}:${RemoteDir}/deploy/"
  if ($LASTEXITCODE -ne 0) { Fail "scp 上传后端执行体失败" }
  & scp $srcPkg "${remote}:${RemoteDir}/"
  if ($LASTEXITCODE -ne 0) { Fail "scp 上传后端源码包失败" }
}

& scp $pkg "${remote}:${RemoteDir}/"
if ($LASTEXITCODE -ne 0) { Fail "scp 上传安装包失败（检查网络、密码、目录权限）" }

# ── 5. 服务器端替换 + 重建 + 校验 ────────────────────────
# 先换后端再换前端：后端构建失败时前端保持旧版，两者不会错配
if ($Backend) {
  Step "服务器端发布后端（同步源码 / 重建镜像 / 健康检查）"
  & ssh $remote "cd $RemoteDir && bash deploy/deploy-backend.sh dms-backend-src.tgz"
  $exitBackend = $LASTEXITCODE
  if ($exitBackend -ne 0) {
    if (Test-Path $pkg) { Remove-Item $pkg -Force -ErrorAction SilentlyContinue }
    if (Test-Path $srcPkg) { Remove-Item $srcPkg -Force -ErrorAction SilentlyContinue }
    Fail "后端发布失败（exit $exitBackend），前端未发布，线上仍是旧版本"
  }
}

Step "服务器端发布前端（替换 dist / 重建镜像 / 健康检查）"
# 兼容旧版本：早期脚本被放在项目根，这里顺手清掉，避免两份混淆
& ssh $remote "cd $RemoteDir && rm -f deploy-frontend.sh && bash deploy/deploy-frontend.sh dms-dist.tgz"
$exit = $LASTEXITCODE

# ── 6. 本地清理 ─────────────────────────────────────────
if (Test-Path $pkg) { Remove-Item $pkg -Force -ErrorAction SilentlyContinue }
if (Test-Path $srcPkg) { Remove-Item $srcPkg -Force -ErrorAction SilentlyContinue }
if ($exit -ne 0) { Fail "服务器端发布失败（exit $exit），请看上方输出（失败会自动回滚 dist）" }

Write-Host ""
Write-Host "完成。浏览器强刷：Ctrl/Cmd+Shift+R" -ForegroundColor Green
