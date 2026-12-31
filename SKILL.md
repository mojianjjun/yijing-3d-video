---
name: yijing-3d-video
description: "做易经视频、周易视频、讲一爻、讲一卦、八卦 3D 视频、爻变动画、建爻卡、生成一集易经、检查易经成片时使用：《周易》全书视频生成（Remotion + three.js），从一集 JSON 渲染出 1080×1920 竖屏 MP4，配宣纸古籍排版、朱砂印章、逐句字幕和 edge-tts 配音。四层贯通：资料层（经传全文数据表、爻卡、六家注疏定位）→ 剧本层（JSON 剧本与校验）→ 组件层（三维爻卦、二维示意图、注疏卡、史例卡、小篆）→ 季控层（全书目录、进度台账、一致性校验）。两条线：抖音逐爻 60 秒（386 集）和长视频精讲（91 集）。内置六十四卦卦辞、386 条爻辞、易传全文（彖象文言系辞说卦序卦杂卦，双库核对）、爻位关系、读音替身表、渲染前校验、成片检查（安全区、响度、无声）与一键自测。"
tags: [周易, 易经, 国学, 短视频, Remotion, three.js, 抖音, 爻卡, edge-tts, 全书]
metadata:
  tags: yijing, 周易, 易经, remotion, three.js, video, 3d, 国学, 八卦, 爻辞, 易传, 爻卡
  version: "2.8.0"
---

# 易经全书视频（Remotion + three.js）

一集 = 一份 JSON。爻与卦是几何组件，场景是组件的组合，时间轴由配音时长驱动。
**剧本从爻卡上长出来，爻卡从资料库里长出来。** 没审过的卡不写剧本，没过检查的片不交付。

一个技能、四层结构，按「你现在要做什么」找入口：

| 你要做的事 | 去哪一层 | 入口 |
|---|---|---|
| 补或重建经传数据表 | 1 资料层 | `tools/build_yizhuan.py` |
| **精讲线骨架**（一卦一集，6–12 分钟） | 2 剧本层 | `tools/script_long.py <卦号>` 自动生成 L00N.json，润色讲解句后 `make_episode.py L00N` 出片 |
| **卦级规划**（卦眼、六爻递进、前后卦） | 1 资料层 | `tools/plan_hex.py new <卦号>` 生成骨架，填 `season/plan/<卦号>.json`；没规划的卦不能写剧本 |
| 给某一爻建卡 | 1 资料层 | `tools/build_cards.py` → [references/card-guide.md](references/card-guide.md) |
| 爻卡两轮独立盲审（写卡之后） | 1 资料层 | `tools/review_cards.py`（两份提示词模板 `references/card-review-prompt.md`、`card-review-prompt-2.md`） |
| 抽审页（可选：想看卡时用） | 1 资料层 | `tools/review_page.py` |
| 改了任何脚本或组件之后 | 全部 | `tools/selftest.py` |
| 生成发布文案（标题、简介、话题、署名） | 4 季控层 | `tools/make_publish.py` |
| 审片：对着每场画面写意见 | 4 季控层 | `tools/review_sheet.py` |
| **一条命令出一集**（校验→配音→渲染→响度归一→检查→文案→全季校验→审片页） | 全部 | `tools/make_episode.py` |
| 从爻卡写剧本（生成提示词） | 2 剧本层 | `tools/script_from_card.py`（提示词模板 `references/script-from-card.md`） |
| 给爻卡补史例细节（年龄、地点、原话） | 1 资料层 | `tools/story_detail.py` → 写进卡片 `story_detail`，验收逐字回查刻本 |
| 看画面会不会被抖音界面挡住 | 3 组件层 | `tools/safe_preview.py` |
| 核对剧本里的引文 | 1 资料层 | `E:\dsh\易经\资料库\工具\核对依据.py` |
| 写一集剧本 | 2 剧本层 | [references/episode-schema.md](references/episode-schema.md) |
| 渲染、出片、成片检查 | 3 组件层 | 下文「出片七步」 |
| 看进度、做全季一致性校验 | 4 季控层 | `tools/season_check.py` → `season/PROGRESS.md` |
| 加新画面组件 | 3 组件层 | [references/visual-style.md](references/visual-style.md) |

## 目录

```
yijing-3d-video/
├─ SKILL.md                    本文件：路由
├─ season/                     4 季控层
│  ├─ config.json              全季配置：节奏、音色、字体、署名、六家注疏、旧稿清单
│  ├─ series.json              全书目录：1434 个单元 → 386 短视频集 + 91 长视频集，带进度
│  ├─ cast.json                64 卦共用卦表：上下卦、错卦、综卦、六爻
│  ├─ PROGRESS.md              进度台账（season_check.py 自动写）
│  └─ cards/                   爻卡：HHH-K.json；_raw/ 是原始材料包（逐字切自六家注疏源书，可当原文样本用）
├─ tools/                      1 资料层 + 4 季控层的脚本
│  ├─ build_yizhuan.py         解析易传 → 数据表，双库核对
│  ├─ build_series.py          生成全书目录与卦表
│  ├─ build_cards.py           切出某爻的原始材料包（六家注疏 + 经传 + 爻位）；程传、集注是无标点刻本，原样切出
│  ├─ verify_cards.py          爻卡机器验收：引文逐字回查、字段硬规则
│  ├─ review_cards.py          交叉审调度：plan → apply → approve / rework
│  ├─ make_episode.py          一条命令出一集
│  ├─ script_long.py           精讲线骨架：一卦一集，引文与注疏自动取，讲解句待润色
│  ├─ plan_hex.py              卦级规划：骨架、校验；没规划的卦不能写剧本
│  ├─ script_from_card.py      从爻卡生成「写剧本」提示词（带卦内第几步与上一步；前置条件由脚本守）
│  ├─ story_detail.py          到正史刻本里定位史例细节（年龄、地点、原话），产出填卡材料
│  ├─ safe_preview.py          安全区预览：成片叠上平台界面遮挡区
│  ├─ make_publish.py          发布文案生成器
│  ├─ review_sheet.py          审片页：按场截图 + 意见框，一键复制给 AI
│  ├─ yjlib.py                 公共模块：文本归一化（繁简、异体、去标点）
│  ├─ season_check.py          全季一致性校验 + 进度回写 + 总联系表
│  └─ selftest.py              一键自测（含视觉回归、字体检查）
├─ data/                       核对报告与异文表（yizhuan-report.json、yizhuan-variants.md）；定位报告 locate-report.json（各书命中数、不足四家需人工找书的爻）
├─ template/                   3 组件层 + 2 剧本层的工具（同步到工程）
│  ├─ src/data/                hexagrams.ts（经）yizhuan.ts（传）relations.ts（爻位关系）trigrams.ts platform.json（平台安全区）
│  ├─ src/ui/ scenes/ three/   画面组件
│  └─ scripts/                 validate.py tts.py normalize.py check.py batch.ps1（其中 pronounce_data.py 是读音表，配音与校验共用）
│                                这些脚本会同步到渲染工程根目录的 scripts/ 下
├─ references/                 规范：剧本字段、爻卡、交叉审提示词、内容、视觉、排错
└─ tests/                      反向样例 + 视觉标准图（selftest.py 用）
```

资料库（2110 份、6558 万字）在技能之外：`E:\dsh\易经\资料库`，路径写在 `season/config.json` 的 `library`。

## 全书范围

| 部分 | 单元数 | 归到哪一集 |
|---|---|---|
| 经 · 卦辞 64、爻辞 386（含用九用六） | 450 | 短视频每爻 1 集，卦辞并入该卦初爻集 |
| 传 · 彖传 64、大象 64、小象 386 | 514 | 彖、大象并入初爻集；小象随爻 |
| 传 · 文言 9 段、系辞 252 句、说卦 63、序卦 95、杂卦 52 | 471 | 长视频线 |

编号规则：短视频 `ep{卦序}{爻序两位}`（ep101 = 乾初九，ep100 = 乾用九）；长视频 `L{卦序三位}`，传专题 `LW` `LX1` `LX2` `LS` `LU` `LZ`。全集清单见 `season/series.json`。

## 前置检查（每个新机器一次）

```bash
node -v                                              # ≥ 20
ffmpeg -version | head -1                            # ffmpeg 与 ffprobe 都要在 PATH
python -c "import edge_tts; print('edge-tts ok')"    # 缺则 pip install edge-tts
python -c "import opencc; print('opencc ok')"        # 建卡、解析易传要用：pip install opencc-python-reimplemented
```

字体：楷体（KaiTi）、Noto Serif SC；**片名和卦名用崇羲篆体**（`Chong Xi Small Seal`，安装包在 `E:\dsh\易经\字体\`，为当前用户安装即可）；读刻本语料的异体字要装花园明朝（HanaMinA + HanaMinB）。没装崇羲篆体会回退楷体，画面正常只是没有小篆。

## 最快路径：一条命令

剧本已经有了（或用卡片写好了）：

```bash
python <技能>/tools/make_episode.py ep101            # 校验→配音→渲染→响度归一→成片检查→发布文案→全季校验→审片页
python <技能>/tools/make_episode.py ep301 --from-card  # 还没剧本：先生成「从卡片写剧本」的提示词，派子代理写
```

任何一步不过就停。环境变量 `YJ_PROJECT` 可指定工程目录（默认 `D:\yijing-video`）。下面是每一步的细节，排错时看。

## 出片七步（细节）

**结构变体**：抖音剧本顶层必须写 `structure`：`misread` 反误读型、`debate` 分歧型（两家对立，原话逐字取卡片）、`failure` 反例型（史例栽了）。`script_from_card.py` 按卡片给建议（史例有败亡 → 反例，否则分歧；分歧不值得讲可退回反误读）。全季校验查两条：连续三集不得同型，分歧型不得过半。

**在哪运行**：下文凡 `<工程>/scripts/` 开头的命令都在**渲染工程根目录**下运行（默认 `D:\yijing-video`，可用环境变量 `YJ_PROJECT` 改），脚本源码在 `template/scripts/`，建工程时同步过去；`<技能>/tools/` 下的命令在任意目录都能跑。

### 0. 卦级规划（每一卦第一次做时）

```bash
python <技能>/tools/plan_hex.py new 3 4        # 屯、蒙：按目录生成骨架（卦辞、彖、大象、序卦前后条、六爻递进占位）
python <技能>/tools/plan_hex.py check 3 4       # 校验：卦眼、卦主、递进步数、强爻、序卦白话都填了
```

骨架里的 `eye`（卦眼一句话）、`steps`（六爻各一步：`word` 一个字、`line` 一句白话）、`xugua.why`（上一卦为什么走到这一卦）、`strong` / `weak`（哪些爻值得单出短视频）由 AI 填，依据是卦辞、彖传和该卦的爻卡。规划写好才建卡、写剧本：`script_from_card.py` 会把「这是第几步、上一步是什么、下一卦为什么来」写进提示词，剧本每场带 `step`、收尾预告用规划的下一步。

### 1. 建卡（每一爻第一次做时）

```bash
python <技能>/tools/build_cards.py 3 1-6      # 屯卦六爻的原始材料包 → season/cards/_raw/
```

材料包里的《程氏易传》《周易集注》是**无标点刻本：原样切出、不改一个字，标点由压卡时加**；其余四家有标点。每卦最后一爻（上六 / 上九）的材料包会多切一截、带进下一卦的开头，压卡时不要把它算作此爻的内容。
《折中》里引的程传是**节引**，多数在句中截断后接「集说」（如蛊六四「夫柔顺之」、鼎九三「其才足以」），不能当作带标点的程传全文来用，也不能据此回答「有没有现成的标点版」。

然后按 [references/card-guide.md](references/card-guide.md) 把材料包压成卡片 `season/cards/003-1.json`，三步放行：

1. **机器验收**：`python <技能>/tools/verify_cards.py` 逐条回查引文（必须逐字来自材料包）和字段硬规则，不过的退回重压。
2. **独立 AI 交叉审**：`python <技能>/tools/review_cards.py plan` 生成提示词，派一个**没参与写卡**的子代理去审；审完 `review_cards.py apply` 回写，有严重问题的卡退回（`review_cards.py rework <卡号>` 生成重做提示词），通过的标 `ai-approved`。
3. **第二轮独立盲审**：`review_cards.py plan --round 2` 换成考据员角色（只查卡片的话对不对得上它引的原文），再派一个**没写卡、也没审过第一轮**的子代理；`apply --round 2` 回写，通过的标 `approved`。**两轮独立盲审都过才算放行。** 人工抽审是可选项（`review_page.py --open` 随时可看），不是放行条件。

**没通过两轮盲审的卡不写剧本**——`season_check.py` 会拦（只认 `ai-approved` 以上的状态）。

### 2. 准备渲染工程（每个机器一次，之后一直复用）

```powershell
powershell -ExecutionPolicy Bypass -File "<技能目录>/scripts/scaffold.ps1" -Project D:\yijing-video
```

工程已存在时只同步代码，不动你的 `content/`、配音、分镜和成片。技能升级后再跑一次。本机（192.168.22.187）的常驻工程是 `D:\yijing-video`。bash 环境用 `scripts/scaffold.sh <目标目录>`。

### 3. 写一集：`content/epNNN.json`

字段见 [references/episode-schema.md](references/episode-schema.md)。要点：

- 4–7 个场景，每个场景一句口播（≤ 30 字）。**原则、边界、史例、注疏从该爻的卡片里取**，`basis` 写清来自哪家。
- **逐爻（抖音 60 秒，当前主线）**：顶层 `"pace": "douyin"`，`hook`（断言，≤ 15 字）→ `hexagram` + `yao`（原文，可用 `voiceName` 换引文声部）→ `principle` × 2 → `boundary` → `outro`（金句 + 自动预告下一爻）。
- **讲一卦、讲卦辞彖传（慢节奏）**：`trigrams`（上下卦分解）→ `hexagram`（卦辞）→ `ruler`（爻位标尺）/ `relations`（应、承、乘）/ `cuozong`（错综对照）→ `commentary`（多家注疏并列）/ `story`（史例卡）→ `quote` 收尾。
- 讲某一爻就写 `yao`（1–6；乾、坤可写 0）：该爻自动高亮，爻题和爻辞自动从数据表带出，**不要手打经文**。
- 屏显文字用繁体（含史例的人名），口播用简体。
- 现成范例：`content/ep101.json`（逐爻）、`content/demo.json`（全部组件演示）。

### 4. 校验 → 配音 → 时间轴

**版式与安全区**：抖音的账号名、文案、音乐条会盖住画面底部约 480px，右侧按钮列约 150px。抖音节奏的版式（`LAYOUT.douyin`）把卦象、文字、字幕、印章全部收进安全区，字幕在 y≈1352 而不是贴底；慢节奏版式不受影响。数值与依据在 `template/src/data/platform.json`，成片检查读同一份文件；改版式后跑 `tools/selftest.py --visual`，它有六个场景的固定样张把关。

```bash
python <工程>/scripts/validate.py content/ep101.json     # 可单独跑；tts.py 也会自动先跑
python <工程>/scripts/tts.py content/ep101.json
# -> public/audio/ep101/NN-<指纹>.mp3 + src/data/episodes/ep101.json（含每场景 frames）
```

- 有 ERROR 就不会配音。校验项：卦和爻是否存在、爻变前后是否同一卦、口播字数、阿拉伯数字、屏显简体字、引文出处与背景卦是否一致、新场景的必填项、合规红线词。
- 配音文件名带「文案 + 音色 + 语速」指纹：改了字自动重配，没改的复用。合成成功才落盘，不留半截文件。
- 音色健康检查：`python <工程>/scripts/tts.py content/ep101.json --check`（或 `--voice zh-CN-xxx`），一分钟知道某个音色是否还在。主音色连续失败会**告警**后落到备用男声，并把回退写进分镜的 `voiceFallback`，不会悄悄换；主音色恢复后重跑自动换回。
- 引擎：默认 `edge-tts`（需联网）。本地备用 `"engine": "kokoro"`（Apache-2.0，离线；中文音色是编号如 `zm_009`，首次运行需能访问 HF 镜像下载权重）。只在两个触发点切换：edge-tts 音色再被下线、账号准备开通变现。两种引擎走同一套读音替身表，多音字都已验证。
- 音色：旁白默认 `zh-CN-YunjianNeural`；**引文声部**在场景里写 `"voiceName": "zh-CN-YunyangNeural"`（原来的 Yunye 已被微软下线，会连续失败）。语速跟 `pace` 走：`classic` 为 `-8%`，`douyin` 为 `+10%`。
- **自测分层**：`python <技能>/tools/selftest.py --fast` 秒级（15 条单元测试 + 数据表 + 定位规则），改脚本后先跑它；不带参数 10 秒内跑完七项；`--visual` 多做视觉回归与抖音安全区。
- **不干瘪**：每集口播至少一个具体名词（地点 / 年龄 / 数字 / 官职）、一句引语或对话、一个具体处境，收尾是动作不是金句。校验器会查前两条里能量化的部分，细则见 [references/content-guide.md](references/content-guide.md)。
- 多音、生僻字读音表在 `<工程>/scripts/pronounce_data.py`（源码在 `template/scripts/`）（105 条：否→痞、屯→谆、观→灌、姤→构、夬→怪、爻→摇、乾→前……），**配音和校验共用这一份**：校验先按配音同样的方式替换，再判断还有没有风险，所以不会把「是否」「观望」误报成多音字。听到读错的字直接加进表；单集临时补的在顶层写 `pronounce`。

### 5. 预览与渲染

```bash
npx remotion still Episode out/f.png --frame=120 --props=src/data/episodes/ep101.json   # 先出静帧
npx remotion studio                                                                      # 实时调
npx remotion render Episode out/ep101.mp4 --props=src/data/episodes/ep101.json          # 约 2 分钟
```

`--props` 必须指向 `src/data/episodes/` 下由 tts.py 生成的文件，不是 `content/`。批量：`<工程>/scripts/batch.ps1`。

### 5.5 响度归一

```bash
python <工程>/scripts/normalize.py out/ep101.mp4     # 两遍法归一到 -16 LUFS、真峰值 -1.5 dBTP，几秒完成
```

全季响度一致，抖音不会因为你的片子偏小声而吃亏。`make_episode.py` 和 `batch.ps1` 都会自动做。

### 6. 成片检查（不过不交付）

```bash
python <工程>/scripts/check.py out/ep101.mp4
```

自动核对七项：时长 = 分镜帧数之和、分辨率、有音轨、最长静止画面 ≤ 2 秒、**安全区**（见第 4 步）、**无声**（最长连续无声 ≤ 3 秒）、**响度**（-16 LUFS ± 1.5、真峰值 ≤ -1 dBTP）；生成 `out/<id>.sheet.jpg` 联系表。渲完先看联系表。机器检查全过只说明形式合格，**读音对不对只能听**：发布前随机听两句，尤其是读音表没覆盖的字。想看某个成片在抖音里会被挡住哪里：`python <技能>/tools/safe_preview.py out/ep101.mp4 --times 3,12`。

### 6.5 审片（出片后）

```bash
python <技能>/tools/review_sheet.py ep101 --open     # 生成 out/review/ep101/index.html 并打开
```

每个场景一张图（取正中一帧）配口播和意见框，有意见就写，点「复制全部意见」把文字贴给 AI 去改。回退了备用音色的句子会标出来。

### 7. 全季一致性校验（每出一集）

```bash
python <技能>/tools/season_check.py D:\yijing-video              # 校验 + 回写进度
python <技能>/tools/season_check.py D:\yijing-video --sheet 10   # 另出总联系表
```

按 `season/config.json` 核对每条逐爻集：节奏、音色、卦爻与目录一致、钩子开场预告收尾、原则和边界有依据、时长上限、**爻卡已通过交叉审**、发布文案带署名。进度写进 `season/PROGRESS.md`。

出片后生成发布文案：`python <技能>/tools/make_publish.py ep101`（或 `--all` 给所有已出片的集），文案带小篆署名。

改过任何脚本或组件后跑 `python <技能>/tools/selftest.py`（约 1 分钟；加 `--visual` 多做视觉回归，约 2 分钟），全绿才算改完。

建卡之前凭记忆写的旧剧本登记在 `config.json` 的 `legacy_scripts`，台账里标「旧稿」，不算合格剧本，不要发布。

## 组件一览（3 组件层）

| 类 | 组件 | 场景类型 |
|---|---|---|
| 画面（三维） | 卦象生长、爻高亮、爻变、八卦盘 | `hexagram` `morph` `wheel` |
| 画面（二维示意图） | 上下卦分解、爻位标尺、爻关系线、错综对照 | `trigrams` `ruler` `relations` `cuozong` |
| 文字 | 经文竖排卡、爻题爻辞自动带出、金句印章、边界卡、预告卡、注疏对照卡、史例卡 | `quote` `text` `hook` `principle` `boundary` `outro` `commentary` `story` |
| 音频 | 旁白声部、引文声部、读音表 | `voice` `voiceName` `pronounce` |
| 小篆 | 片名、卦名、爻变卦名 | 自动 |

二维示意图共用 `src/ui/YaoDiagram.tsx`，爻间距、颜色、位置全季统一。爻位关系（当位、中、应、承乘、错综、变爻）在 `src/data/relations.ts`，全是纯函数，与建卡脚本同一套规则。

## 必须遵守的 Remotion / three.js 规则

- 所有 3D 动画只能由 `useCurrentFrame()` 驱动，**禁止 `useFrame`**，否则渲染闪烁
- `<ThreeCanvas>` 内的 `<Sequence>` 必须 `layout="none"`；整集只用一个 `ThreeCanvas`
- `gl={{ alpha: true, toneMapping: THREE.NoToneMapping }}`：透明底让宣纸透出，无色调映射保金色
- 场景边界用 `PaperFlash` 闪白遮住 3D 内容切换
- 卦象缓慢推近有上限（基础 0.95、最多 1.085 倍），否则顶部的爻会顶进角落标签
- 二维示意图的呼吸缩放封顶 1.04 再叠加轻微摆动：不越界，也不静止

## 文字与内容规范

- **经文只用数据表里的**：`hexagrams.ts` 收 64 卦辞 + 384 爻辞 + 用九用六；`yizhuan.ts` 收易传全文（由 `tools/build_yizhuan.py` 从殆知阁解析、与 Kanseki 刻本逐句核对，97.8% 命中，异文表在 `data/yizhuan-variants.md`）。体例统一：`无咎` 用「无」、`于` 不用「於」、`凶` 不用「兇」、`為` 不用「爲」。
- 引用出处写清到卦和篇，如《周易 · 乾 · 象傳》。
- 现代译注有版权，不整段照搬；国学梦只取观点。
- 每句解读写 `basis`；定位「传统文化解读」，不做占卜算命、改运化解（校验脚本会拦这些词，国学梦的运势财运婚姻页在建卡时已排除）。
- **发布时每条视频的简介末尾加一行**：`篆书字体：崇羲篆体（王心怡、季旭昇，CC BY-ND 3.0 TW）`。字体授权要求，不可省略；不要改动它的字形。
- 详细规范见 [references/content-guide.md](references/content-guide.md)。

## 排错

见 [references/troubleshooting.md](references/troubleshooting.md)：edge-tts 失败与音色下线、WebGL 失败、字体缺失、示意图越界、标签被压、校验报错怎么改。

## 方向与状态

**全书总规划**：[season/plan/全书总规划.md](season/plan/全书总规划.md)。64 卦是 64 种处境、386 爻是处境里的位置、易传是使用说明；按《序卦传》切 11 篇（上经 5、下经 6），四条产品线（逐爻短视频 386、卦级精讲 64、易传专题 37、全书导览 14），以篇为里程碑。做任何一集前先看它在篇里的位置。

- **配音引擎：edge-tts 为主，kokoro 为本地备用**，参数与两个切换触发点见第 4 步；评估记录在 `E:\dsh\易经\配音对比-Edge与Kokoro.md`。
- 声音克隆暂不做。

- 主线：抖音逐爻 386 集；长视频精讲线（74 集 + 传专题）复用同一批爻卡，待短视频线跑顺后从乾卦起周更。
- 现状（2026-12-31）：第一篇「天地之始」乾坤屯蒙四卦完成——26 张爻卡两轮独立盲审通过，24 集短视频出片，篇首导览 ov01 出片；精讲线（B 线）样板 L001 乾卦精讲出片（6 分 17 秒，50 场，一问贯穿、一人走完六步、六步后回头、用九作答；画面带六步进度轨），骨架由 `tools/script_long.py` 自动生成。其余 10 篇按同一流程推进。
- 横屏版、封面、与发布技能的对接：暂不做。
