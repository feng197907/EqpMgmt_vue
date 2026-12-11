<#
.SYNOPSIS
  DMS 一键发布（git 模式）：本地提交并推送到 GitHub，服务器拉取后自动构建部署。

.DESCRIPTION
  只负责本地 git add / commit / push；服务器端的拉取 + 构建 + 重启由
  服务器上的 deploy/deploy-from-git.sh 完成（可选 webhook 自动触发）。

.EXAMPLE
  .\deploy\push.ps1
  提交所有改动并推送（会自动生成提交信息）

.EXAMPLE
  .\deploy\push.ps1 -Message "修复扫码按钮图标"
  指定提交信息

.EXAMPLE
  .\deploy\push.ps1 -PushOnly
  不提交，只推送已有本地提交（用于网络恢复后补推）
#>
[CmdletBinding()]
param(
  [string]$Message = "",
  [switch]$PushOnly
)

$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot

function Step([string]$msg) { Write-Host "==> $msg" -ForegroundColor Cyan }
function Fail([string]$msg) { Write-Host "[ERROR] $msg" -ForegroundColor Red; exit 1 }

Push-Location $root
try {
  $branch = (git rev-parse --abbrev-ref HEAD).Trim()
  Step "当前分支：$branch"

  if (-not $PushOnly) {
    $status = (git status --porcelain).Trim()
    if (-not $status) {
      Step "工作区无改动，跳过提交"
    } else {
      if (-not $Message) {
        $stamp = Get-Date -Format "yyyy-MM-dd HH:mm"
        $Message = "update: $stamp"
      }
      Step "提交改动：$Message"
      git add -A
      if ($LASTEXITCODE -ne 0) { Fail "git add 失败" }
      git commit -m $Message
      if ($LASTEXITCODE -ne 0) { Fail "git commit 失败（可能是 hooks 拦截）" }
    }
  }

  Step "推送到 origin/$branch"
  git push origin $branch
  if ($LASTEXITCODE -ne 0) { Fail "git push 失败（检查网络/代理；服务器部署需等推送成功）" }

  $head = (git rev-parse --short HEAD).Trim()
  Write-Host ""
  Write-Host "✅ 已推送 $head 到 GitHub" -ForegroundColor Green
  Write-Host "服务器随后执行：cd /opt/eqpmgmt && bash deploy/deploy-from-git.sh" -ForegroundColor Yellow
} finally {
  Pop-Location
}
