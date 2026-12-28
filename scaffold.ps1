# 把技能模板同步到一个渲染工程。Windows 用这个，bash 版见 scaffold.sh。
#
# 用法：
#   powershell -ExecutionPolicy Bypass -File scripts/scaffold.ps1                       # 默认工程 D:\yijing-video
#   powershell -ExecutionPolicy Bypass -File scripts/scaffold.ps1 -Project D:\yijing-video -Install
#
# 行为：
#   工程不存在 -> 从模板新建（含示例集），-Install 或工程没有 node_modules 时执行 npm install
#   工程已存在 -> 只同步代码（src 除 episodes、scripts、配置文件），不动 content/、public/audio/、out/、src/data/episodes/
#                  这样技能升级后一条命令即可跟进，已做的集不受影响
param(
  [string]$Project = "D:\yijing-video",
  [switch]$Install
)
$ErrorActionPreference = "Stop"
$Template = Join-Path (Split-Path $PSScriptRoot -Parent) "template"
if (!(Test-Path (Join-Path $Template "package.json"))) { throw "模板不存在: $Template" }

$Fresh = !(Test-Path $Project)
New-Item -ItemType Directory -Force $Project | Out-Null
foreach ($d in "public\audio", "src\data\episodes", "out", "content") {
  New-Item -ItemType Directory -Force (Join-Path $Project $d) | Out-Null
}

# 代码：总是覆盖。注意 src\data 只同步文件，不同步 episodes\ 子目录（那里是工程自己生成的分镜）
foreach ($d in "src\scenes", "src\three", "src\ui", "scripts") {
  $dst = Join-Path $Project $d
  New-Item -ItemType Directory -Force $dst | Out-Null
  Copy-Item (Join-Path $Template "$d\*") $dst -Recurse -Force
}
Get-ChildItem (Join-Path $Template "src\data") -File | ForEach-Object {
  Copy-Item $_.FullName (Join-Path $Project "src\data\$($_.Name)") -Force
}
foreach ($f in "package.json", "tsconfig.json", "remotion.config.ts", "README.md",
               "src\Episode.tsx", "src\index.ts", "src\Root.tsx", "src\theme.ts", "src\types.ts") {
  Copy-Item (Join-Path $Template $f) (Join-Path $Project $f) -Force
}

# 新建工程才带示例集
if ($Fresh) {
  foreach ($f in "content\ep001.json", "src\data\episodes\ep001.json") {
    $dst = Join-Path $Project $f
    New-Item -ItemType Directory -Force (Split-Path $dst -Parent) | Out-Null
    Copy-Item (Join-Path $Template $f) $dst
  }
  New-Item -ItemType Directory -Force (Join-Path $Project "public\audio\ep001") | Out-Null
  Copy-Item (Join-Path $Template "public\audio\ep001\*") (Join-Path $Project "public\audio\ep001")
}

if ($Install -or !(Test-Path (Join-Path $Project "node_modules"))) {
  Push-Location $Project
  try { npm install --no-audit --no-fund; if ($LASTEXITCODE -ne 0) { throw "npm install 失败" } } finally { Pop-Location }
}

Write-Host ""
Write-Host "$(if ($Fresh) {'已新建工程'} else {'已同步代码到工程'}): $Project"
Write-Host "下一步（在工程目录执行）："
if ($Fresh) {
  Write-Host "  cd $Project"
  Write-Host "  python scripts\validate.py content\ep001.json"
  Write-Host "  python scripts\tts.py content\ep001.json"
  Write-Host "  npx remotion render Episode out\ep001.mp4 --props=src\data\episodes\ep001.json"
  Write-Host "  python scripts\check.py out\ep001.mp4"
} else {
  Write-Host "  cd $Project"
  Write-Host "  python scripts\tts.py content\<集>.json      # 源文件没改则直接复用配音"
  Write-Host "  npx remotion render Episode out\<集>.mp4 --props=src\data\episodes\<集>.json"
  Write-Host "  python scripts\check.py out\<集>.mp4"
}
