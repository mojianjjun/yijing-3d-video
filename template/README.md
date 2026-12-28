# 易经 3D 视频（Remotion + three.js）

一集 = 一份 JSON。流程：校验 → 配音 → 渲染 → 成片检查，任一步不过就停。

```bash
npm install
python scripts/validate.py content/ep001.json                       # 渲染前校验（tts.py 也会先跑）
python scripts/tts.py content/ep001.json                             # 配音 + 时间轴 -> src/data/episodes/ep001.json
npx remotion still Episode out/f.png --frame=120 --props=src/data/episodes/ep001.json   # 先看一帧
npx remotion studio                                                   # 实时预览（可选）
npx remotion render Episode out/ep001.mp4 --props=src/data/episodes/ep001.json
python scripts/check.py out/ep001.mp4                                 # 时长 / 分辨率 / 音轨 / 静止 + 静帧联系表
powershell -ExecutionPolicy Bypass -File scripts/batch.ps1           # 批量：全部集一次走完
```

新建一集：复制 `content/ep001.json` 为 `content/ep002.json`，改 `id` 和场景。讲某一爻就在场景里写 `yao`，爻题和爻辞自动带出。

目录：

- `content/`                  人写的集数据（源）
- `src/data/episodes/`        tts.py 输出（含 frames / voiceFile / voiceDur），勿手改
- `src/data/hexagrams.ts`     六十四卦数据：卦序 / 卦名 / 爻 / 卦辞 / 爻辞 / 用九用六
- `src/scenes/Scene3D.tsx`    场景类型：wheel / hexagram / morph / quote / text
- `src/ui/Overlay.tsx`        文字层版式；`src/ui/Caption.tsx` 逐句字幕
- `src/three/`                爻、八卦盘、太极、相机、灯光
- `scripts/validate.py`       渲染前校验；`--data` 校验数据表
- `scripts/tts.py`            配音（edge-tts + 读音替身 + 指纹缓存）
- `scripts/check.py`          成片检查 + 联系表
- `scripts/batch.ps1`         批量出片