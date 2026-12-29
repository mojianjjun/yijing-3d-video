# 批量出片：对 content/<id>.json 依次 校验 -> 配音 -> 渲染 -> 成片检查。任一步失败即停。
# 用法（项目根目录）：powershell -ExecutionPolicy Bypass -File scripts/batch.ps1 [-Only ep001,ep002] [-SkipCheck]
#   只想重渲、不想重配配音的集，先确认 content 没改（没改则 tts.py 全部复用缓存）。
param(
  [string]$Only = "",
  [switch]$SkipCheck
)
$ErrorActionPreference = "Stop"
New-Item -ItemType Directory -Force out | Out-Null

$files = Get-ChildItem content/ep*.json
if ($Only) {
  $set = $Only.Split(",")
  $files = $files | Where-Object { $set -contains $_.BaseName }
}
if (!$files) { throw "content/ 下没有可处理的集" }

foreach ($c in $files) {
  $name = $c.BaseName
  Write-Host "[$(Get-Date -Format HH:mm:ss)] ==> $name  配音"
  python scripts/tts.py $c.FullName
  if ($LASTEXITCODE -ne 0) { throw "校验或配音未通过: $name" }

  Write-Host "[$(Get-Date -Format HH:mm:ss)] ==> $name  渲染"
  npx remotion render Episode "out/$name.mp4" --props="src/data/episodes/$name.json"
  if ($LASTEXITCODE -ne 0) { throw "render failed: $name" }
# 响度归一到 -16 LUFS：全季一致，抖音不会被自动压小声
python scripts/normalize.py "out/$name.mp4"
if ($LASTEXITCODE -ne 0) { throw "normalize failed: $name" }

  if (!$SkipCheck) {
    Write-Host "[$(Get-Date -Format HH:mm:ss)] ==> $name  检查"
    python scripts/check.py "out/$name.mp4"
    if ($LASTEXITCODE -ne 0) { throw "成片检查未通过: $name，看 out/$name.sheet.jpg" }
  }
}
Write-Host "[$(Get-Date -Format HH:mm:ss)] All done."
Write-Host ""
Write-Host "发布时别忘了：每条视频简介末尾加一行署名（崇羲篆体授权要求）——"
Write-Host "  篆书字体：崇羲篆体（王心怡、季旭昇，CC BY-ND 3.0 TW）"