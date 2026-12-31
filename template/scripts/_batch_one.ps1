# 单集出片（batch.ps1 的工作单元）：校验 -> 配音 -> 渲染 -> 响度归一 -> 成片检查。在项目根目录运行。
param([Parameter(Mandatory)][string]$Name, [switch]$SkipCheck)
# Windows PowerShell 5.1 在重定向时会把 node 的 stderr 警告（three.js 弃用提示）当成致命错误，所以这里只看退出码
$ErrorActionPreference = "Continue"
$log = "out/_$Name.log"
New-Item -ItemType Directory -Force out | Out-Null
"[$(Get-Date -Format HH:mm:ss)] $Name 配音" | Tee-Object -FilePath $log
python scripts/tts.py "content/$Name.json" *>> $log
if ($LASTEXITCODE -ne 0) { "✗ $Name 校验或配音未通过，见 $log"; exit 1 }
"[$(Get-Date -Format HH:mm:ss)] $Name 渲染" | Tee-Object -FilePath $log -Append
npx remotion render Episode "out/$Name.mp4" --props="src/data/episodes/$Name.json" *>> $log
if ($LASTEXITCODE -ne 0) { "✗ $Name render failed，见 $log"; exit 1 }
python scripts/normalize.py "out/$Name.mp4" *>> $log
if ($LASTEXITCODE -ne 0) { "✗ $Name normalize failed，见 $log"; exit 1 }
if (!$SkipCheck) {
  "[$(Get-Date -Format HH:mm:ss)] $Name 检查" | Tee-Object -FilePath $log -Append
  python scripts/check.py "out/$Name.mp4" --episode "src/data/episodes/$Name.json" *>> $log
  if ($LASTEXITCODE -ne 0) { "✗ $Name 成片检查未通过，看 out/$Name.sheet.jpg"; exit 1 }
}
"[$(Get-Date -Format HH:mm:ss)] $Name 完成" | Tee-Object -FilePath $log -Append
exit 0
