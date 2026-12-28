# yijing-3d-video

《周易》**全书**视频生成技能（Remotion + three.js + edge-tts）：内置经传全文数据表、爻卡流水线、全书目录与全季一致性校验。短视频逐爻 386 集，长视频精讲 91 集。
一集 = 一份 JSON，渲染出 1080×1920 竖屏 MP4。

![场景预览](docs/preview-scenes.jpg)

## 效果

| 场景类型 | 画面 |
|---|---|
| `wheel` | 3D 八卦盘：双金环、八个三画卦（阳爻金色金属、阴爻墨漆）、中央太极，缓慢旋转浮动 |
| `hexagram` | 六十四卦任意一卦，六爻自下而上生长，轻摆展示立体厚度；写 `yao` 即高亮要讲的那一爻，爻题、爻辞自动上屏 |
| `morph` | 爻变：差异爻实时裂开 / 合并并带微光，自动显示「乾 → 姤 · 天風姤」 |
| `quote` | 金句大字 + 朱砂印章弹簧盖下 |
| `text` | 纯文字 |
| `hook` | 开场断言：大字 + 卦象快速弹出，当前爻亮起（抖音逐爻） |
| `principle` | 卦象压暗常驻，讲这一爻的意思或案例（抖音逐爻） |
| `boundary` | 朱砂细框的边界卡：什么情况下不适用（抖音逐爻） |
| `outro` | 金句盖章，自动预告下一爻（抖音逐爻） |
| `trigrams` | 二维示意图：上下卦先拉开各标「震下」「坎上」，再合拢成整卦 |
| `ruler` | 爻位标尺：左侧位（初…上），右侧爻题与当位、得中 |
| `relations` | 爻关系线：右侧应线（初四、二五、三上），下方承、乘图例 |
| `cuozong` | 错卦、本卦、综卦并列 |
| `commentary` | 注疏对照卡：爻辞当标题，多家注疏并列 |
| `story` | 史例卡：人物大标题 + 一句故事 |

视觉：宣纸底、楷体竖排、朱砂印、逐句字幕——与「TTS + 字幕 + 渐变背景」类视频一眼可分。

## v2.0（2026-12-28）—— 贯穿《周易》全书

- **数据**：易传全文入表（彖传、大象、小象、文言、系辞、说卦、序卦、杂卦），与 Kanseki 刻本逐句核对，一致性 98.3%；用字体例与经文统一
- **爻卡流水线**：`build_cards.py` 定位六家注疏原文 → AI 压卡 → `verify_cards.py` 机器验收 → `review_cards.py` 独立 AI 交叉审 → 人工每卦抽审一张
- **全书目录**：`series.json` 1435 个单元，映射到短视频 386 集 + 长视频 91 集
- **一致性**：`season_check.py` 全季校验（没通过交叉审的卡不能写剧本）、进度台账、总联系表；`selftest.py` 一键自测（正反向回归、爻卡验收、字体检查、视觉回归快照）
- **新组件**：上下卦分解、爻位标尺、爻关系线、错综对照、注疏对照卡、史例卡、引文声部、崇羲篆体
- **配音**：音色健康检查、主音色失效告警回退、本地备用引擎 Kokoro
- **发布**：`make_publish.py` 生成带署名的文案；`review_sheet.py` 审片页

## v1.2（2026-12-25）

- **主线定为抖音逐爻**（[方案](docs/strategy-2026-12-24-douyin-90day.md) 已确认）：60 秒把一爻翻译成一个职场决策原则。
+- **节奏预设** `"pace": "douyin"`：语速 +10%、出声快、留白短、字号放大 1.3 倍、场景直接切不闪白。
+- **四种新场景**：`hook`（开场断言）、`principle`（卦象常驻讲原则）、`boundary`（边界卡）、`outro`（金句盖章并自动预告下一爻）。
+- **`basis` 字段**：每句解读标注依据，只给人审看，不进成片。
+- 首批 10 条已出片：乾卦六爻、坤卦前四爻，单条约 40 秒。
+- 暂不做：声音克隆、横屏版、发布对接。

## v1.1（2026-12-25）

- **爻辞**：数据表补全 384 条爻辞和乾「用九」、坤「用六」，爻题按阴阳自动生成。两个公开文本源逐爻比对，分歧按通行本裁定（来源与校对过程写在 `hexagrams.ts` 文件头）。
- **讲一爻**：场景写 `yao`，该爻高亮、其余压暗，爻题爻辞自动带出，不再手打经文。
- **渲染前校验** `scripts/validate.py`：卦爻是否存在、爻变是否同卦、字数、阿拉伯数字、屏显简体字、引文出处与背景卦是否一致、合规红线词。有 ERROR 不配音。
- **成片检查** `scripts/check.py`：时长、分辨率、音轨、最长静止 ≤ 2 秒，并出静帧联系表。
- **配音**：文件名带文案指纹，改字自动重配；读音替身表解决否、屯、观、姤、夬、爻等多音生僻字。
- **逐句字幕**：简体，按标点切块，底部烧录，`subtitles: false` 关闭。
- **Windows 脚手架** `scripts/scaffold.ps1`：已有工程只同步代码，不动已做的集。
- 去掉了对 `remotion-best-practices` 技能的依赖，必要规则已写进本技能。

![片头](docs/preview-intro.jpg)

## 安装为技能

```
npx skills add https://github.com/mojianjjun/yijing-3d-video
```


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
python scripts/validate.py content/ep001.json                             # 渲染前校验
python scripts/tts.py content/ep001.json                                  # 校验 + 配音 + 时间轴
npx remotion render Episode out/ep001.mp4 --props=src/data/episodes/ep001.json
python scripts/check.py out/ep001.mp4                                     # 成片检查 + 联系表
```
Windows 已有工程用 `powershell -ExecutionPolicy Bypass -File scripts/scaffold.ps1 -Project <工程目录>` 同步代码。

前置：Node ≥ 20、ffmpeg + ffprobe、Python 3 + edge-tts（`pip install edge-tts`）、楷体（KaiTi）或 Noto Serif SC 字体。片名和卦名用**崇羲篆体**（[小学堂](https://xiaoxue.iis.sinica.edu.tw/chongxi/)，CC BY-ND 3.0，可商用、须署名、不得改作），没装时回退楷体。
首次渲染会自动下载 Chrome Headless Shell（约 130 MB）；32 秒成片本机约 3 分钟。

## 新建一集

复制 `template/content/ep001.json` → `ep002.json`，改 `id` 和场景，跑 `tts.py` 再渲染。讲某一爻就在场景里写 `yao`。
做抖音逐爻：顶层加 `"pace": "douyin"`，六个场景按 `hook → hexagram → principle ×2 → boundary → outro`。
字段说明见 [references/episode-schema.md](references/episode-schema.md)；
六十四卦数据（卦序 / 六爻 / 繁体卦辞 / 爻辞）在 `template/src/data/hexagrams.ts`，用卦序 `1` 或卦名 `"乾"` 引用。
内容规范（经文出处、解读边界、合规、文风）见 [references/content-guide.md](references/content-guide.md)。

## 目录

```
SKILL.md              技能入口：工作流、必须遵守的 Remotion/three.js 规则
references/           JSON 字段说明 · 视觉规范 · 内容规范 · 排错
docs/                 方向讨论稿（抖音 90 天方案，未确认）
scripts/              scaffold.sh（新建）/ scaffold.ps1（Windows，新建或同步）
template/             可运行的 Remotion 项目模板（含示例集 ep001 与配音）
  scripts/            validate.py · tts.py · check.py · batch.ps1
```

## 技术要点

- 爻是一个几何组件：`split` 0→1 即阳变阴，`grow` 控制生长，`glow` 爻变微光
- 整集共用一个 `ThreeCanvas`，场景用 `<Sequence layout="none">` 切换，相机按场景切换
- 所有 3D 动画由 `useCurrentFrame()` 驱动（禁止 `useFrame`），`NoToneMapping` 保持金色
- 时间轴由配音时长驱动：`tts.py` 用 ffprobe 量出每段时长，写入 `frames`
