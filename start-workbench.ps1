#requires -Version 7.0
# AI Career Workbench 一键启动脚本
# 作用：启动 PostgreSQL -> 确认开发库迁移到最新 -> 启动 API 与 Web -> 打开浏览器
# 已在运行的服务会自动跳过，不会重复启动或结束现有进程。

$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location -LiteralPath $root

function Test-PortOpen {
    param([int]$Port)
    $client = [System.Net.Sockets.TcpClient]::new()
    try {
        $task = $client.ConnectAsync('127.0.0.1', $Port)
        return ($task.Wait(500) -and $client.Connected)
    } catch {
        return $false
    } finally {
        $client.Dispose()
    }
}

function Wait-Port {
    param([int]$Port, [int]$TimeoutSeconds, [string]$Label)
    $deadline = (Get-Date).AddSeconds($TimeoutSeconds)
    while ((Get-Date) -lt $deadline) {
        if (Test-PortOpen $Port) { return $true }
        Start-Sleep -Milliseconds 800
    }
    Write-Host "[超时] $Label (端口 $Port) 在 $TimeoutSeconds 秒内未就绪" -ForegroundColor Red
    return $false
}

Write-Host '=== AI Career Workbench 启动 ===' -ForegroundColor Cyan

# 1. 环境变量
if (-not (Test-Path -LiteralPath '.env')) {
    Copy-Item -LiteralPath '.env.example' -Destination '.env'
    Write-Host '[提示] 未找到 .env，已从 .env.example 复制，请按需检查其中的数据库配置。' -ForegroundColor Yellow
}

# 2. PostgreSQL
Write-Host '[1/5] 启动数据库 (acw-db)...'
& docker compose --env-file .env -f infra/compose.yaml up -d
if ($LASTEXITCODE -ne 0) { Write-Host '[失败] docker compose 启动失败，请确认 Docker Desktop 正在运行。' -ForegroundColor Red; exit 1 }
if (-not (Wait-Port -Port 5432 -TimeoutSeconds 30 -Label 'PostgreSQL')) { exit 1 }

# 3. 受控前向迁移（幂等：已是最新时直接返回）
Write-Host '[2/5] 检查开发库迁移状态 (workbench -> 0012)...'
Push-Location -LiteralPath (Join-Path $root 'apps\api')
try {
    & '.venv\Scripts\python.exe' 'migrations\mvp_ar_upgrade_workbench.py'
    if ($LASTEXITCODE -ne 0) { Write-Host '[失败] 开发库迁移脚本执行失败，请查看上方输出。' -ForegroundColor Red; exit 1 }
} finally {
    Pop-Location
}

# 4. 后端 API :8000
if (Test-PortOpen 8000) {
    Write-Host '[3/5] API 已在运行 (127.0.0.1:8000)，跳过启动。'
} else {
    Write-Host '[3/5] 启动 API (127.0.0.1:8000)...'
    Start-Process -FilePath (Join-Path $root 'apps\api\.venv\Scripts\python.exe') `
        -ArgumentList '-m', 'uvicorn', 'app.main:app', '--host', '127.0.0.1', '--port', '8000' `
        -WorkingDirectory (Join-Path $root 'apps\api') -WindowStyle Minimized
    if (-not (Wait-Port -Port 8000 -TimeoutSeconds 60 -Label 'API')) { exit 1 }
}

# 5. 前端 Web :3000
if (Test-PortOpen 3000) {
    Write-Host '[4/5] Web 已在运行 (127.0.0.1:3000)，跳过启动。'
} else {
    Write-Host '[4/5] 启动 Web (127.0.0.1:3000)...'
    Start-Process -FilePath 'npm.cmd' -ArgumentList 'run', 'dev:web' `
        -WorkingDirectory $root -WindowStyle Minimized
    if (-not (Wait-Port -Port 3000 -TimeoutSeconds 120 -Label 'Web')) { exit 1 }
}

# 6. 打开浏览器
Write-Host '[5/5] 打开工作台 http://127.0.0.1:3000' -ForegroundColor Green
Start-Process 'http://127.0.0.1:3000'
Write-Host '启动完成。API 与 Web 分别运行在最小化窗口中，关闭窗口即停止对应服务。' -ForegroundColor Green