# 批量渲染：src/data/episodes/*.json -> out/<id>.mp4
# 用法（项目根目录）：powershell -ExecutionPolicy Bypass -File scripts/batch.ps1 [-Only ep001,ep002]
param(
  [string]$Only = ""
)
$ErrorActionPreference = "Stop"
New-Item -ItemType Directory -Force out | Out-Null

$files = Get-ChildItem src/data/episodes/*.json
if ($Only) {
  $set = $Only.Split(",")
  $files = $files | Where-Object { $set -contains $_.BaseName }
}

foreach ($f in $files) {
  $name = $f.BaseName
  Write-Host "==> Rendering $name"
  npx remotion render Episode "out/$name.mp4" --props=$($f.FullName)
  if ($LASTEXITCODE -ne 0) { throw "render failed: $name" }
}
Write-Host "All done."
