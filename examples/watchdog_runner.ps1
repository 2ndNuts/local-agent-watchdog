$ErrorActionPreference = 'Continue'

$repoDir = Split-Path -Parent $PSScriptRoot
$pythonExe = 'python'
$botScript = Join-Path $repoDir 'src\watchdog_bot.py'
$logDir = Join-Path $repoDir 'logs'
$stdoutLog = Join-Path $logDir 'watchdog_stdout.log'
$stderrLog = Join-Path $logDir 'watchdog_stderr.log'
$runnerLock = Join-Path $logDir 'watchdog_runner.lock'

function Write-RunnerLog([string]$path, [string]$message) {
  $ts = Get-Date -Format 'yyyy-MM-dd HH:mm:ss'
  Add-Content -Path $path -Value "[$ts] $message"
}

function Get-WatchdogBotProcess {
  Get-CimInstance Win32_Process -ErrorAction SilentlyContinue | Where-Object {
    $_.Name -match '^(python|pythonw|py)(\.exe)?$' -and $_.CommandLine -match 'watchdog_bot\.py'
  }
}

New-Item -ItemType Directory -Force -Path $logDir | Out-Null
Set-Location $repoDir

if (Test-Path $runnerLock) {
  try {
    $existingPid = Get-Content $runnerLock -ErrorAction Stop | Select-Object -First 1
    if ($existingPid -match '^\d+$') {
      $proc = Get-Process -Id ([int]$existingPid) -ErrorAction SilentlyContinue
      if ($proc) {
        Write-RunnerLog $stdoutLog "another watchdog_runner is already active (pid=$existingPid); exiting"
        exit 0
      }
    }
  } catch {}
}
Set-Content -Path $runnerLock -Value $PID

try {
  while ($true) {
    $bots = @(Get-WatchdogBotProcess)
    if ($bots.Count -ge 1) {
      Write-RunnerLog $stdoutLog "watchdog bot already running (pid=$($bots[0].ProcessId)); sleep 10s"
      Start-Sleep -Seconds 10
      continue
    }

    Write-RunnerLog $stdoutLog 'starting watchdog bot'
    try {
      $p = Start-Process -FilePath $pythonExe -ArgumentList $botScript -WorkingDirectory $repoDir -RedirectStandardOutput $stdoutLog -RedirectStandardError $stderrLog -PassThru -WindowStyle Hidden
      $p.WaitForExit()
      Write-RunnerLog $stdoutLog "watchdog exited with code $($p.ExitCode); restarting in 5s"
    } catch {
      Write-RunnerLog $stderrLog "runner exception: $($_.Exception.Message)"
    }
    Start-Sleep -Seconds 5
  }
} finally {
  try {
    if (Test-Path $runnerLock) {
      $lockPid = Get-Content $runnerLock -ErrorAction SilentlyContinue | Select-Object -First 1
      if ($lockPid -eq "$PID") {
        Remove-Item $runnerLock -Force -ErrorAction SilentlyContinue
      }
    }
  } catch {}
}
