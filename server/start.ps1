# ============================================================
# 高校课程评价系统 - 后端一键启动脚本
# 用法：在 server 目录下执行   .\start.ps1
# 若提示脚本被禁止运行，用：
#   powershell -ExecutionPolicy Bypass -File .\start.ps1
# ============================================================

# 始终以脚本所在目录为工作目录（无论从哪里调用）
Set-Location $PSScriptRoot

Write-Host "==== 后端启动 ====" -ForegroundColor Cyan

# ---------- 1) 检查 Python ----------
if (-not (Get-Command python -ErrorAction SilentlyContinue)) {
    Write-Host "[错误] 未找到 python，请先安装 Python 3.10+ 并加入 PATH" -ForegroundColor Red
    exit 1
}
Write-Host "[1/4] Python 版本: $(python --version)" -ForegroundColor Green

# ---------- 2) 检查依赖（核心包能否导入） ----------
python -c "import flask, flask_sqlalchemy, flask_jwt_extended, flask_cors, openpyxl, requests" 2>$null
if ($LASTEXITCODE -ne 0) {
    Write-Host "[2/4] 检测到依赖缺失，正在安装 requirements.txt ..." -ForegroundColor Yellow
    python -m pip install -r requirements.txt
    if ($LASTEXITCODE -ne 0) {
        Write-Host "[错误] 依赖安装失败，请检查网络或 pip 源" -ForegroundColor Red
        exit 1
    }
} else {
    Write-Host "[2/4] 依赖已就绪" -ForegroundColor Green
}

# ---------- 3) 首次运行：数据库不存在则初始化演示数据 ----------
if (-not (Test-Path ".\instance\app.db")) {
    Write-Host "[3/4] 未发现数据库，执行 seed.py 初始化演示数据 ..." -ForegroundColor Yellow
    python seed.py
    if ($LASTEXITCODE -ne 0) {
        Write-Host "[错误] 数据库初始化失败" -ForegroundColor Red
        exit 1
    }
} else {
    Write-Host "[3/4] 数据库已存在（如需重置：删除 instance\app.db 后重跑本脚本）" -ForegroundColor Green
}

# ---------- 4) 启动服务（已开启热重载，改代码自动重启） ----------
Write-Host "[4/4] 启动后端 http://localhost:5000  （按 Ctrl+C 退出）" -ForegroundColor Cyan
python app.py

