---
name: yijing-3d-video
description: 易经/周易 3D 动效视频生成（Remotion + three.js）。用爻、卦、八卦盘、太极等 3D 几何组件，配宣纸古籍排版、竖排文字、朱砂印章和 edge-tts 配音，从一集 JSON 数据渲染出 1080×1920 竖屏 MP4。当用户说"做易经视频""周易视频""八卦 3D 视频""爻变动画""国学 3D 视频""用 Remotion 做易经""生成一集易经"时使用。
metadata:
  tags: yijing, 周易, 易经, remotion, three.js, video, 3d, 国学, 八卦
  version: "1.0"
---

# 易经 3D 视频（Remotion + three.js）

一集 = 一份 JSON。爻与卦是几何组件，场景是组件的组合，时间轴由配音时长驱动。
视觉上刻意区别于"TTS + 字幕 + 渐变背景"类视频（如 moshuo-video）：每一帧都是 three.js 实时渲染的 3D 画面。

## 适用

- 易经/周易题材竖屏短视频（抖音、视频号、小红书）：六十四卦逐卦、爻变演示、八卦入门、金句
- 需要卦象动画（生长、拆分、爻变、八卦盘旋转）的内容
- 不适用：真人口播；AI 生成实拍画面可作为素材嵌入，但不是本技能的主体

## 工作流

### 0. 前置检查（每个新项目一次）

```bash
node -v                                              # ≥ 20
ffmpeg -version | head -1                            # ffmpeg 与 ffprobe 都要在 PATH
python -c "import edge_tts; print('edge-tts ok')"    # 缺则 pip install edge-tts
```

字体：Windows 自带 楷体（KaiTi）、Noto Serif SC、宋体 即可，缺 Noto 时自动回退宋体。

### 1. 初始化项目

```bash
bash "<技能目录>/scripts/scaffold.sh" <目标目录>
cd <目标目录> && npm install
```

已有 Remotion 项目：复制 `template/src`、`template/scripts`、`template/content` 过去即可。

### 2. 写一集：`content/epNNN.json`

字段见 [references/episode-schema.md](references/episode-schema.md)。要点：

- 4–6 个场景，每个场景一句口播（≤ 30 字），`min` 给足留白
- 结构：`wheel` 或 `hexagram` 开场抓眼 → `hexagram`/`morph` 讲核心 → `quote` 金句收尾并盖章
- 卦用卦序（1–64）或卦名引用，六十四卦数据在 `src/data/hexagrams.ts`（含繁体卦辞）
- 屏显文字用繁体（古籍感），口播文案用简体

### 3. 配音 + 时间轴

```bash
python scripts/tts.py content/ep001.json
# -> public/audio/ep001/01.mp3 …  +  src/data/episodes/ep001.json（含每场景 frames）
```

音色在 JSON 的 `voice` 字段改（默认 `zh-CN-YunjianNeural`，`rate` 默认 `-8%`）。已有 mp3 会复用，`--force` 重生成。

### 4. 预览与渲染

```bash
npx remotion still Episode out/f.png --frame=120 --props=src/data/episodes/ep001.json   # 先出静帧
npx remotion studio                                                                      # 实时调
npx remotion render Episode out/ep001.mp4 --props=src/data/episodes/ep001.json          # 约 3 分钟 / 32 秒
```

批量渲染：`powershell -ExecutionPolicy Bypass -File scripts/batch.ps1`

### 5. 交付前检查

- 每个场景抽 1 帧：3D 内容、文字位置、印章是否正确
- `ffprobe` 时长 = 各场景 `frames` 之和 ÷ 30
- 听一遍配音是否被截断（`frames` 必须 ≥ lead + 配音时长 + 留白，tts.py 已保证）

## 必须遵守的 Remotion / three.js 规则

- 所有 3D 动画只能由 `useCurrentFrame()` 驱动，**禁止 `useFrame`**，否则渲染闪烁
- `<ThreeCanvas>` 内的 `<Sequence>` 必须 `layout="none"`
- 整集只用一个 `ThreeCanvas`，场景切换靠 Sequence；相机按场景在 `CameraDirector` 里切换
- `gl={{ alpha: true, toneMapping: THREE.NoToneMapping }}`：透明底让宣纸透出，无色调映射保金色
- 场景边界用 `PaperFlash` 闪白遮住 3D 内容切换
- 字幕、BGM、AI 配图、音效等需求：先加载 `remotion-best-practices` 技能再动手

## 视觉规范（摘要）

宣纸 `#F3EBD8` · 墨 `#1C1A17` · 朱砂 `#B23A2E` · 金 `#D6A84A` · 墨漆 `#2B2521`；标题楷体，正文 Noto Serif SC；竖排 `writing-mode: vertical-rl`；3D 画布上移 380px，文字从 1070px 起；单段动效 20–40 帧，缓入缓出。详见 [references/visual-style.md](references/visual-style.md)。

## 内容规范

- 定位"传统文化解读"，不做占卜算命、改运化解（平台限流红线）
- 引用原文标出处，如《周易 · 乾 · 文言》；现代译注有版权，不整段照搬
- 卦辞爻辞用 `src/data/hexagrams.ts` 里的繁体公版文本

## 排错

见 [references/troubleshooting.md](references/troubleshooting.md)：edge-tts NoAudioReceived、WebGL 失败、字体缺失、音频 404、渲染慢。

## 扩展

- 新场景类型：`src/types.ts` 加类型 → `src/scenes/Scene3D.tsx` 的 `Scene3D` 加分派 → 需要新机位就加到 `src/three/rig.tsx`
- 横屏：`src/theme.ts` 改 `W/H` 与 `CANVAS_SHIFT`，`Overlay.tsx` 里的 `top` 值按比例调
- AI 配图：在 `quote`/`text` 场景加 `<Img>` / `<OffthreadVideo>`（见 remotion-best-practices 的 images / videos 规则）
