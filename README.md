# yijing-3d-video

易经 / 周易 **3D 动效视频**生成技能：Remotion + three.js + edge-tts。
一集 = 一份 JSON，渲染出 1080×1920 竖屏 MP4。

![场景预览](docs/preview-scenes.jpg)

## 效果

| 场景类型 | 画面 |
|---|---|
| `wheel` | 3D 八卦盘：双金环、八个三画卦（阳爻金色金属、阴爻墨漆）、中央太极，缓慢旋转浮动 |
| `hexagram` | 六十四卦任意一卦，六爻自下而上生长，轻摆展示立体厚度 |
| `morph` | 爻变：差异爻实时裂开 / 合并并带微光，自动显示「乾 → 姤 · 天風姤」 |
| `quote` | 金句大字 + 朱砂印章弹簧盖下 |
| `text` | 纯文字 |

视觉：宣纸底、楷体竖排、朱砂印、大留白——与"TTS + 字幕 + 渐变背景"类视频一眼可分。

![片头](docs/preview-intro.jpg)

## 安装为技能

把本仓库放进技能目录即可（DSH / Codex：`~/.agents/skills/`，Claude Code：`~/.claude/skills/`）：

```bash
git clone git@github.com:mojianjjun/yijing-3d-video.git ~/.agents/skills/yijing-3d-video
```

OpenViking：`ov skills add https://github.com/mojianjjun/yijing-3d-video`

之后在对话里说"做一集易经视频""八卦 3D 视频""爻变动画"即可触发。

## 快速开始

```bash
bash ~/.agents/skills/yijing-3d-video/scripts/scaffold.sh ~/projects/yijing --install
cd ~/projects/yijing
python scripts/tts.py content/ep001.json                                  # 配音 + 时间轴
npx remotion render Episode out/ep001.mp4 --props=src/data/episodes/ep001.json
```

前置：Node ≥ 20、ffmpeg + ffprobe、Python 3 + edge-tts（`pip install edge-tts`）、楷体（KaiTi）或 Noto Serif SC 字体。
首次渲染会自动下载 Chrome Headless Shell（约 130 MB）；32 秒成片本机约 3 分钟。

## 新建一集

复制 `template/content/ep001.json` → `ep002.json`，改 `id` 和场景，跑 `tts.py` 再渲染。
字段说明见 [references/episode-schema.md](references/episode-schema.md)；
六十四卦数据（卦序 / 六爻 / 繁体卦辞）在 `template/src/data/hexagrams.ts`，用卦序 `1` 或卦名 `"乾"` 引用。

## 目录

```
SKILL.md              技能入口：工作流、必须遵守的 Remotion/three.js 规则
references/           JSON 字段说明 · 视觉规范 · 排错
scripts/scaffold.sh   项目脚手架
template/             可运行的 Remotion 项目模板（含示例集 ep001 与配音）
```

## 技术要点

- 爻是一个几何组件：`split` 0→1 即阳变阴，`grow` 控制生长，`glow` 爻变微光
- 整集共用一个 `ThreeCanvas`，场景用 `<Sequence layout="none">` 切换，相机按场景切换
- 所有 3D 动画由 `useCurrentFrame()` 驱动（禁止 `useFrame`），`NoToneMapping` 保持金色
- 时间轴由配音时长驱动：`tts.py` 用 ffprobe 量出每段时长，写入 `frames`
