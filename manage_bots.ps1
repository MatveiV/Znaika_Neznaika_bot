param(
    [ValidateSet("start", "stop", "restart", "status")]
    [string]$Action = "status"
)

$ErrorActionPreference = "Stop"

$ProjectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$VenvPython = Join-Path $ProjectRoot ".venv311\Scripts\python.exe"
$LogsDir = Join-Path $ProjectRoot "logs"

$Bots = @(
    @{ Name = "neznayka"; Script = "bot_neznayka.py"; Log = "neznayka.log" },
    @{ Name = "znaika";   Script = "bot_znaika.py";   Log = "znaika.log" }
)

function Get-BotProcess {
    param([string]$ScriptName)
    $allPy = Get-CimInstance Win32_Process -Filter "Name='python.exe'"
    return $allPy | Where-Object {
        $_.CommandLine -like "*$ScriptName*"
    }
}

function Start-Bots {
    if (-not (Test-Path $VenvPython)) {
        throw "Не найден интерпретатор: $VenvPython. Сначала создайте окружение .venv311."
    }

    if (-not (Test-Path $LogsDir)) {
        New-Item -ItemType Directory -Path $LogsDir | Out-Null
    }

    foreach ($bot in $Bots) {
        $running = Get-BotProcess -ScriptName $bot.Script
        if ($running) {
            Write-Host "[$($bot.Name)] уже запущен (PID: $($running.ProcessId -join ', '))"
            continue
        }

        $logPath = Join-Path $LogsDir $bot.Log
        $errPath = Join-Path $LogsDir ($bot.Name + ".err.log")
        $proc = Start-Process `
            -FilePath $VenvPython `
            -ArgumentList $bot.Script `
            -WorkingDirectory $ProjectRoot `
            -RedirectStandardOutput $logPath `
            -RedirectStandardError $errPath `
            -PassThru

        Write-Host "[$($bot.Name)] запущен (PID: $($proc.Id)), лог: $logPath, ошибки: $errPath"
    }
}

function Stop-Bots {
    foreach ($bot in $Bots) {
        $running = Get-BotProcess -ScriptName $bot.Script
        if (-not $running) {
            Write-Host "[$($bot.Name)] не запущен"
            continue
        }

        foreach ($proc in $running) {
            try {
                Stop-Process -Id $proc.ProcessId -Force -ErrorAction Stop
                Write-Host "[$($bot.Name)] остановлен (PID: $($proc.ProcessId))"
            }
            catch {
                Write-Host "[$($bot.Name)] PID $($proc.ProcessId) уже завершен"
            }
        }
    }
}

function Show-Status {
    foreach ($bot in $Bots) {
        $running = Get-BotProcess -ScriptName $bot.Script
        if ($running) {
            Write-Host "[$($bot.Name)] RUNNING (PID: $($running.ProcessId -join ', '))"
        }
        else {
            Write-Host "[$($bot.Name)] STOPPED"
        }
    }
}

switch ($Action) {
    "start"   { Start-Bots; Show-Status }
    "stop"    { Stop-Bots; Show-Status }
    "restart" { Stop-Bots; Start-Bots; Show-Status }
    "status"  { Show-Status }
}
