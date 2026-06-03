# ============================================================
# 高校课程评价系统 - 前端一键启动脚本
# 用法：在 frontend 目录下执行   .\start.ps1
# 若提示脚本被禁止运行，用：
#   powershell -ExecutionPolicy Bypass -File .\start.ps1
# ============================================================

# 始终以脚本所在目录为工作目录
Set-Location $PSScriptRoot

Write-Host "==== 前端启动 ====" -ForegroundColor Cyan

# ---------- 1) 检查 Node.js ----------
if (-not (Get-Command node -ErrorAction SilentlyContinue)) {
    Write-Host "[错误] 未找到 node，请先安装 Node.js 18+ （含 npm）" -ForegroundColor Red
    exit 1
}
Write-Host "[1/3] Node 版本: $(node --version)" -ForegroundColor Green

# ---------- 2) 首次运行：未装依赖则 npm install ----------
if (-not (Test-Path ".\node_modules")) {
    Write-Host "[2/3] 未发现 node_modules，正在 npm install ...（首次较慢）" -ForegroundColor Yellow
    npm install
    if ($LASTEXITCODE -ne 0) {
        Write-Host "[错误] npm install 失败，请检查网络或 npm 源" -ForegroundColor Red
        exit 1
    }
} else {
    Write-Host "[2/3] 依赖已就绪" -ForegroundColor Green
}

# ---------- 3) 启动开发服务器（自带热更新 HMR） ----------
Write-Host "[3/3] 启动前端 http://localhost:5173  （按 Ctrl+C 退出）" -ForegroundColor Cyan
Write-Host "      提示：浏览器请用 localhost，不要用 127.0.0.1" -ForegroundColor DarkGray
npm run dev

