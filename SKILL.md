---
name: yijing-3d-video
description: "做易经视频、周易视频、讲一爻、讲一卦、八卦 3D 视频、爻变动画、建爻卡、生成一集易经、检查易经成片时使用：《周易》全书视频生成（Remotion + three.js），从一集 JSON 渲染出 1080×1920 竖屏 MP4，配宣纸古籍排版、朱砂印章、逐句字幕和 edge-tts 配音。四层贯通：资料层（经传全文数据表、爻卡、六家注疏定位）→ 剧本层（JSON 剧本与校验）→ 组件层（三维爻卦、二维示意图、注疏卡、史例卡、小篆）→ 季控层（全书目录、进度台账、一致性校验）。四条产品线：抖音逐爻 386 集、卦级精讲 64 集、易传专题 37 集、全书导览 14 集。内置六十四卦卦辞、386 条爻辞、易传全文（双库核对）、卦级规划、两轮独立盲审、读音替身表、渲染前校验、成片检查与一键自测。"
tags: [周易, 易经, 国学, 短视频, Remotion, three.js, 抖音, 爻卡, edge-tts, 全书]
metadata:
  tags: yijing, 周易, 易经, remotion, three.js, video, 3d, 国学, 八卦, 爻辞, 易传, 爻卡
  version: "2.9.0"
---

# 易经全书视频（Remotion + three.js）

一集 = 一份 JSON。爻与卦是几何组件，场景是组件的组合，时间轴由配音时长驱动。
**剧本从爻卡上长出来，爻卡从资料库里长出来。** 没规划的卦不建卡，没过两轮盲审的卡不写剧本，没过检查的片不交付。

全书蓝图在 [season/plan/全书总规划.md](season/plan/全书总规划.md)：64 卦是 64 种处境、386 爻是处境里的位置、易传是使用说明；按《序卦传》切 11 篇，以篇为里程碑。做任何一集前先看它在篇里的位置。

## 路由：按「你现在要做什么」找入口

| 要做的事 | 入口 |
|---|---|
| 一卦第一次做：写卦级规划 | `tools/plan_hex.py new <卦号>` → 填 `season/plan/<卦号>.json` → `check` |
| 给某一爻建卡并放行 | `tools/build_cards.py` → 按 [references/card-guide.md](references/card-guide.md) 压卡 → `verify_cards.py` → `review_cards.py plan` / `plan --round 2`（两轮独立盲审） |
| 从爻卡写一集短视频 | `tools/script_from_card.py ep105` 生成提示词 → 子代理写 → [references/script-from-card.md](references/script-from-card.md) |
| 写一集精讲（一卦一集） | `tools/script_long.py <卦号>` 生成骨架 → 润色讲解句 → [references/episode-schema.md](references/episode-schema.md)「精讲的脉络」 |
| 写一集导览 | `kind: overview`，范例 `content/ov01.json` |
| 一条命令出一集 | `tools/make_episode.py ep101`（校验→配音→渲染→响度→检查→文案→全季校验→审片页） |
| 批量出片 | `<工程>/scripts/batch.ps1 -Only ep101,ep102 -Jobs 3`（N 集并行） |
| 看进度、全季校验 | `tools/season_check.py <工程>` → `season/PROGRESS.md`（含结构多样性、callback 链、跨集重复提醒） |
| 一篇写完听一遍开头 | `tools/chapter_listen.py <篇号>` 把该篇所有钩子拼成一条音频 |
| 审片、看安全区、发布文案 | `tools/review_sheet.py`、`tools/safe_preview.py`、`tools/make_publish.py` |
| 想看卡 | `tools/review_page.py --open`（可选，不是放行条件） |
| 改了任何脚本或组件 | `tools/selftest.py --fast`（秒级，含可移植性检查）→ `selftest.py` → `--visual` |
| 换机器 / 换 Agent 工具前 | `tools/portability_check.py`：查宿主特有工具引用与写死路径 |
| 排错 | [references/troubleshooting.md](references/troubleshooting.md) |
| 每一步的细节 | [references/pipeline.md](references/pipeline.md) |

工程目录默认 `D:\yijing-video`，环境变量 `YJ_PROJECT` 可改；资料库路径在 `season/config.json` 的 `library`。

## 最快路径

```bash
python <技能>/tools/make_episode.py ep101              # 剧本已有：一条命令出片
python <技能>/tools/make_episode.py ep301 --from-card   # 还没剧本：先生成提示词，派子代理写
```

任何一步不过就停。出片七步的细节、组件一览、内容规范都在 [pipeline.md](references/pipeline.md)。

## 规范一览（references/）

| 文件 | 写什么时看 |
|---|---|
| [pipeline.md](references/pipeline.md) | 出片七步的细节：前置检查、建卡放行、校验配音、渲染、成片检查、全季校验、组件表、内容规范 |
| [card-guide.md](references/card-guide.md) | 压卡：字段、粒度、署名口径、引文规矩 |
| [card-review-prompt.md](references/card-review-prompt.md) / [card-review-prompt-2.md](references/card-review-prompt-2.md) | 两轮独立盲审的提示词模板（`review_cards.py plan` / `plan --round 2` 自动填） |
| [episode-schema.md](references/episode-schema.md) | 剧本字段：短视频三种结构型、精讲骨架与脉络、导览、step / callback / nextLabel |
| [script-from-card.md](references/script-from-card.md) | 从爻卡写短视频的提示词模板（`script_from_card.py` 自动填） |
| [content-guide.md](references/content-guide.md) | 内容口径：不干瘪、出处、合规 |
| [visual-style.md](references/visual-style.md) | 加新画面组件：版式、配色、字体、Remotion 规则 |
| [troubleshooting.md](references/troubleshooting.md) | 排错 |

## 硬规则（校验脚本会拦，这里只列不可破的）

- **经文只用数据表里的**（`hexagrams.ts`、`yizhuan.ts`），不手打；屏显繁体，口播简体。
- **每句解读写 `basis`**，依据里的引文必须在本卡读法、史例细节或经传里逐字找到。
- **爻卡放行**：机器验收 → 第一轮独立盲审 → 第二轮独立盲审（不同子代理），两轮都过才 `approved`。
- **短视频**：顶层 `structure` 三选一（反误读 / 分歧 / 反例）；每场带 `step`；收尾预告指向目录里的下一集；全季连续三集不同型、分歧型不过半。
- **不干瘪**：每集至少一个具体名词、一句引语或对话、一个具体处境；收尾是动作不是金句；「X 不是 A，是 B」全片最多一次。
- **不做占卜算命、改运化解**；国学梦只取观点；现代译注不整段照搬。
- **发布时简介末尾加**：`篆书字体：崇羲篆体（王心怡、季旭昇，CC BY-ND 3.0 TW）`。
- Remotion / three.js：3D 动画只由 `useCurrentFrame()` 驱动，禁 `useFrame`；整集只用一个 `<ThreeCanvas>`，其内 `<Sequence layout="none">`；`gl={{ alpha: true, toneMapping: THREE.NoToneMapping }}`；场景边界用 `PaperFlash`；卦象推近有上限。
- 配音引擎 edge-tts 为主、kokoro 本地备用；读音表 `scripts/pronounce_data.py` 配音与校验共用。

## 目录

```
yijing-3d-video/
├─ SKILL.md          本文件：路由、最快路径、硬规则
├─ season/           config.json（全季配置） series.json（全书目录 + 11 篇 + 导览） cast.json
│                    plan/（卦级规划 + 全书总规划） cards/（爻卡；_raw 原始材料包） PROGRESS.md
├─ tools/            规划、建卡、验收、盲审调度、剧本生成、出片、校验、审片、自测（17 个脚本）
├─ template/         渲染工程模板：src/（数据表、组件、三维）、scripts/（validate tts normalize check batch）
├─ references/       episode-schema（剧本字段 + 精讲脉络）card-guide script-from-card 两份盲审提示词
│                    content-guide visual-style pipeline troubleshooting
├─ data/             核对报告、异文表、定位报告
└─ tests/            单元测试、反向样例、视觉标准图
```

## 全书范围与编号

经 450 单元（卦辞 64、爻辞 386）→ 短视频每爻 1 集，`ep{卦序}{爻序两位}`（ep101 = 乾初九）；传 1036 单元 → 精讲 `L{卦序三位}`、传专题 `LW` `LX1` `LX2` `LS` `LU` `LZ`；导览 `OV-ALL` `OV-UP` `OV-DOWN` `OV-01…11`。全集清单见 `season/series.json`。

## 现状（2026-12-31）

- 第一篇「天地之始」乾坤屯蒙完成：4 份卦级规划、26 张爻卡两轮盲审通过、24 集短视频出片、导览 ov01 出片、精讲 L001 乾卦出片（6 分 17 秒，带六步进度轨）。
- 其余 10 篇按同一流程推进；每篇一个里程碑：导览 + 该篇所有卦的规划、爻卡、短视频、精讲、序卦传集。
- v2.9（2026-12-31）：爻卡机器前置检查（依据引文、看点存疑、数字）、callback 链校验、跨集重复提醒、篇级通听、并行渲染、精讲人物卡、路径参数化、入口瘦身。云端渲染与跨工具实测未做，前提见 pipeline.md。
- 待外部条件：真机预览与首批发布（只有人能做）；易传专题线未开始。
- 暂不做：横屏版、封面、声音克隆。
