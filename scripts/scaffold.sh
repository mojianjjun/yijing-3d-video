#!/usr/bin/env bash
# 把 yijing-3d-video 的项目模板复制到目标目录。
# 用法：bash scaffold.sh <目标目录> [--install]
#   --install  复制后直接执行 npm install
set -euo pipefail

DEST="${1:?用法: bash scaffold.sh <目标目录> [--install]}"
INSTALL="${2:-}"
SRC="$(cd "$(dirname "$0")/.." && pwd)/template"

if [ ! -f "$SRC/package.json" ]; then
  echo "模板不存在: $SRC" >&2
  exit 1
fi

mkdir -p "$DEST/public/audio" "$DEST/src/data/episodes" "$DEST/out"
cp -r "$SRC"/. "$DEST"/
echo "已复制模板到 $DEST"

if [ "$INSTALL" = "--install" ]; then
  cd "$DEST"
  npm install --no-audit --no-fund
fi

cat <<EOF

下一步：
  cd "$DEST"
  python scripts/tts.py content/ep001.json
  npx remotion still Episode out/f.png --frame=120 --props=src/data/episodes/ep001.json
  npx remotion render Episode out/ep001.mp4 --props=src/data/episodes/ep001.json
EOF
