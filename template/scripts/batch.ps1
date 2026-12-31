# 批量出片：对 content/<id>.json 逐集 校验 -> 配音 -> 渲染 -> 响度归一 -> 成片检查（每集由 _batch_one.ps1 完成）。
# 用法（项目根目录）：powershell -ExecutionPolicy Bypass -File scripts/batch.ps1 [-Only ep001,ep002] [-SkipCheck] [-Jobs 3]
#   -Jobs N：N 集同时渲染（默认 1 顺序跑）。渲染是纯 CPU 计算，4 核机器 3 路最稳；内存 16GB 以上可开到 4。
#   每集日志在 out/_<id>.log；任一集失败不影响其他集，最后汇总并以非零退出。
#   只想重渲、不想重配配音的集，先确认 content 没改（没改则 tts.py 全部复用缓存）。
param(
  [string]$Only = "",
  [switch]$SkipCheck,
  [int]$Jobs = 1
)
$ErrorActionPreference = "Stop"
New-Item -ItemType Directory -Force out | Out-Null

$files = Get-ChildItem content/*.json | Where-Object { $_.BaseName -match '^(ep\d+|L\d+|ov\d+)$' } | Sort-Object Name
if ($Only) {
  $set = $Only.Split(",")
  $files = $files | Where-Object { $set -contains $_.BaseName }
}
if (!$files) { throw "content/ 下没有可处理的集" }

$one = Join-Path $PSScriptRoot "_batch_one.ps1"
$pwsh = (Get-Process -Id $PID).Path
$queue = [System.Collections.Queue]::new()
foreach ($c in $files) { $queue.Enqueue($c.BaseName) }
$running = @{}
$fails = @(); $done = 0
while ($queue.Count -or $running.Count) {
  while ($queue.Count -and $running.Count -lt $Jobs) {
    $n = $queue.Dequeue()
    $args = @('-ExecutionPolicy', 'Bypass', '-File', $one, '-Name', $n) + $(if ($SkipCheck) { @('-SkipCheck') } else { @() })
    $p = Start-Process -FilePath $pwsh -ArgumentList $args -NoNewWindow -PassThru -RedirectStandardOutput "out/_$n.out" -RedirectStandardError "out/_$n.err"
    $null = $p.Handle          # 先缓存句柄，否则进程退出后读不到 ExitCode（会误判为失败）
    $running[$p.Id] = @{ p = $p; name = $n }
  }
  Start-Sleep -Seconds 5
  foreach ($id in @($running.Keys)) {
    $p = $running[$id].p
    if ($p.HasExited) {
      $n = $running[$id].name; $done++
      $tail = Get-Content "out/_$n.out" -ErrorAction SilentlyContinue | Select-Object -Last 1
      if ($p.ExitCode -ne 0) { $fails += "$n（$(Get-Content "out/_$n.out" -ErrorAction SilentlyContinue | Where-Object { $_ -match '^✗' } | Select-Object -First 1)）" }
      Write-Host "[$(Get-Date -Format HH:mm:ss)] $done/$($files.Count)  $n  $(if ($p.ExitCode -eq 0) { '✓' } else { '✗' })"
      $running.Remove($id)
    }
  }
}
Write-Host "[$(Get-Date -Format HH:mm:ss)] 全部完成：$($files.Count) 集，失败 $($fails.Count) 集"
$fails | ForEach-Object { Write-Host "  ✗ $_" }
if ($fails.Count) { exit 1 }
Write-Host ""
Write-Host "发布时别忘了：每条视频简介末尾加一行署名（崇羲篆体授权要求）——"
Write-Host "  篆书字体：崇羲篆体（王心怡、季旭昇，CC BY-ND 3.0 TW）"
