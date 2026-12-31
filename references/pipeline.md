# 出片流水线（细节）

> 入口 SKILL.md 只给路由和硬规则；这一份是每一步的细节，排错时看。

## 前置检查（每个新机器一次）

```bash
node -v                                              # ≥ 20
ffmpeg -version | head -1                            # ffmpeg 与 ffprobe 都要在 PATH
python -c "import edge_tts; print('edge-tts ok')"    # 缺则 pip install edge-tts
python -c "import opencc; print('opencc ok')"        # 建卡、解析易传要用：pip install opencc-python-reimplemented
```

字体：楷体（KaiTi）、Noto Serif SC；**片名和卦名用崇羲篆体**（`Chong Xi Small Seal`，安装包在 `<资料库>\字体\`，为当前用户安装即可）；读刻本语料的异体字要装花园明朝（HanaMinA + HanaMinB）。没装崇羲篆体会回退楷体，画面正常只是没有小篆。

## 在哪运行

凡 `<工程>/scripts/` 开头的命令都在**渲染工程根目录**下运行（默认 `D:\yijing-video`，环境变量 `YJ_PROJECT` 可改），脚本源码在 `template/scripts/`，建工程时同步过去；`<技能>/tools/` 下的命令在任意目录都能跑。

## 0. 卦级规划（每一卦第一次做时）

```bash
python <技能>/tools/plan_hex.py new 3 4        # 屯、蒙：按目录生成骨架（卦辞、彖、大象、序卦前后条、六爻递进占位）
python <技能>/tools/plan_hex.py check 3 4       # 校验：卦眼、卦主、递进步数、强爻、序卦白话都填了
```

骨架里的 `eye`（卦眼一句话）、`steps`（六爻各一步：`word` 一个字、`line` 一句白话）、`xugua.why`（上一卦为什么走到这一卦）、`strong` / `weak`（哪些爻值得单出短视频）由 AI 填，依据是卦辞、彖传和该卦的爻卡。规划写好才建卡、写剧本：`script_from_card.py` 会把「这是第几步、上一步是什么、下一卦为什么来」写进提示词，剧本每场带 `step`、收尾预告用规划的下一步；精讲的六步进度轨也从这里带出。

## 1. 建卡（每一爻第一次做时）

```bash
python <技能>/tools/build_cards.py 3 1-6      # 屯卦六爻的原始材料包 → season/cards/_raw/
```

材料包里的《程氏易传》《周易集注》是**无标点刻本：原样切出、不改一个字，标点由压卡时加**；其余四家有标点。每卦最后一爻（上六 / 上九）的材料包会多切一截、带进下一卦的开头，压卡时不要把它算作此爻的内容。
《折中》里引的程传是**节引**，多数在句中截断后接「集说」，不能当作带标点的程传全文来用。

然后按 [card-guide.md](card-guide.md) 把材料包压成卡片 `season/cards/003-1.json`，三步放行：

1. **机器验收**：`python <技能>/tools/verify_cards.py` 逐条回查引文（必须逐字来自材料包）、字段硬规则，以及三条机器前置检查：原则与边界的依据引文必须在本卡读法、史例细节或经传里；看点不得把 `risks` 标存疑的说法当结论；史例白话里的数字要在引文或刻本里（只提醒）。
2. **第一轮独立盲审**：`review_cards.py plan` 生成提示词，派一个**没参与写卡**的子代理；`apply` 回写，通过的标 `ai-approved`，退回的 `rework <卡号>` 生成重做提示词。
3. **第二轮独立盲审**：`plan --round 2` 换成考据员角色（只查卡片的话对不对得上它引的原文），再派另一个子代理；`apply --round 2`，通过的标 `approved`。**两轮都过才算放行。** 人工抽审是可选项（`review_page.py --open`），不是放行条件。

署名口径：《御纂周易折中》里李光地自己的案语 author 写「李光地等（折中案）」，「集说」转引的别人写「某某（折中集说引）」。

## 2. 准备渲染工程（每个机器一次）

```powershell
powershell -ExecutionPolicy Bypass -File "<技能>/scripts/scaffold.ps1" -Project <工程>
```

工程已存在时只同步代码，不动 `content/`、配音、分镜和成片。技能升级后再跑一次。bash 环境用 `scripts/scaffold.sh <目标目录>`。

## 3. 写一集：`content/epNNN.json`

字段见 [episode-schema.md](episode-schema.md)。要点：

- 4–7 个场景，每个场景一句口播（≤ 30 字）。原则、边界、史例、注疏从该爻的卡片里取，`basis` 写清来自哪家。
- **逐爻（抖音）**：顶层 `"pace": "douyin"`，`structure` 三选一，`hook` → `hexagram` + `yao` → 主体 → `boundary` → `outro`；每场带 `step`，收尾 `overlay.nextLabel / nextText` 用规划的下一步。
- **精讲**：`kind: long`，`tools/script_long.py <卦号>` 生成骨架后润色，脉络五条见 episode-schema。
- **导览**：`kind: overview`，场景可到 16。
- 讲某一爻就写 `yao`（1–6；乾、坤可写 0）：该爻自动高亮，爻题和爻辞自动从数据表带出，**不要手打经文**。
- 屏显文字用繁体（含史例的人名），口播用简体。
- 现成范例：`content/ep101.json`（逐爻）、`content/ov01.json`（导览）、`content/L001.json`（精讲）、`content/demo.json`（组件演示）。

## 4. 校验 → 配音 → 时间轴

**版式与安全区**：抖音的账号名、文案、音乐条会盖住画面底部约 480px，右侧按钮列约 150px。抖音版式把卦象、文字、字幕、印章全部收进安全区，字幕在 y≈1352；数值与依据在 `template/src/data/platform.json`，成片检查读同一份文件；改版式后跑 `tools/selftest.py --visual`。

```bash
python <工程>/scripts/validate.py content/ep101.json     # 可单独跑；tts.py 也会自动先跑
python <工程>/scripts/tts.py content/ep101.json
# -> public/audio/ep101/NN-<指纹>.mp3 + src/data/episodes/ep101.json（含每场景 frames）
```

- 有 ERROR 就不会配音。校验项：卦爻存在、爻变前后卦、口播字数、阿拉伯数字、屏显简体字、引文出处与背景卦一致、场景必填项、合规红线词、结构型、step。
- 配音文件名带「文案 + 音色 + 语速」指纹：改了字自动重配，没改的复用。合成成功才落盘。
- 音色健康检查：`tts.py content/ep101.json --check`。主音色连续失败会告警后落到备用男声，回退写进分镜 `voiceFallback`。
- 引擎：默认 `edge-tts`（需联网）。本地备用 `"engine": "kokoro"`（离线，音色是编号如 `zm_009`，首次需访问 HF 镜像）。切换触发点：edge-tts 音色再被下线、账号准备开通变现。
- 音色：旁白默认 `zh-CN-YunjianNeural`；引文声部 `"voiceName": "zh-CN-YunyangNeural"`。语速跟 `pace`：`classic` 为 `-8%`，`douyin` 为 `+10%`。
- 读音表 `scripts/pronounce_data.py`（105 条）配音与校验共用；听到读错的字直接加进表，单集临时补在顶层写 `pronounce`。

## 5. 预览与渲染

```bash
npx remotion still Episode out/f.png --frame=120 --props=src/data/episodes/ep101.json   # 先出静帧
npx remotion studio                                                                      # 实时调
npx remotion render Episode out/ep101.mp4 --props=src/data/episodes/ep101.json          # 约 2–4 分钟
```

`--props` 必须指向 `src/data/episodes/` 下由 tts.py 生成的文件。批量：`scripts/batch.ps1 -Episodes ep101,ep102 -Jobs 3`（并行渲染）。

## 5.5 响度归一

```bash
python <工程>/scripts/normalize.py out/ep101.mp4     # 两遍法归一到 -16 LUFS、真峰值 -1.5 dBTP
```

`make_episode.py` 和 `batch.ps1` 都会自动做。

## 6. 成片检查（不过不交付）

```bash
python <工程>/scripts/check.py out/ep101.mp4
```

七项：时长 = 分镜帧数之和、分辨率、音轨、最长静止 ≤ 2 秒、安全区、无声（抖音 ≤ 3 秒 / 慢节奏 ≤ 5 秒）、响度；生成 `out/<id>.sheet.jpg`。**读音对不对只能听**：发布前随机听两句。`safe_preview.py out/ep101.mp4 --times 3,12` 看遮挡。

## 6.5 审片

`python <技能>/tools/review_sheet.py ep101 --open`：每场一图配口播和意见框，复制意见贴给 AI。

## 6.6 篇级通听与跨集重复

- `python <技能>/tools/chapter_listen.py 1 --ov`：把第一篇所有短视频的钩子配音拼成一条音频（约 70 秒），一分钟听完这篇的开头像不像一条线。
- `season_check.py` 会提醒跨集重复：钩子去掉标点后句尾 6 字相同（「两家读成两样」连用三次）、同一史例人物在同一篇里用两次（曹髦在坤上六、屯上六各栽一次）。只提醒不拦，改不改看通听。

## 7. 全季一致性校验

```bash
python <技能>/tools/season_check.py <工程>
python <技能>/tools/season_check.py <工程> --sheet 10
```

核对：节奏、音色、卦爻与目录一致、钩子开场预告收尾、依据、时长上限、爻卡已通过两轮盲审、卦级规划存在、结构多样性（连续三集不同型、分歧型不过半）、callback 链（每集预告指向目录里的下一集）、发布文案带署名；提醒：钩子句式重复、史例人物重复。进度写进 `season/PROGRESS.md`。

出片后生成发布文案：`make_publish.py ep101`（或 `--all`）。

## 云端渲染的前提（目前不具备）

渲染可以离机，但有两道门：**内存**——Remotion 一个 Chromium 页要 1–2 GB，腾讯云那台只有 3 GB（可用 1 GB），三维场景会溢出，要 8 GB 以上；**字体**——本机楷体是微软的，不能拷到 Linux，只有崇羲篆体（CC BY-ND）和思源宋体（OFL）可以。要上云，先换一套开放授权的楷体（如霞鹜文楷，OFL），这是画面风格的改动，要拍板。

## 可移植性

`tools/portability_check.py`（也在 `selftest.py --fast` 里）：文档不引用宿主特有工具名，脚本不写死绝对路径（默认值与环境变量兜底除外），bash 环境有 `scaffold.sh`。换机器只需改环境变量 `YJ_PROJECT`；资料库路径在 `season/config.json`。本机没装其他 Agent 命令行，跨工具实测未做。

## 组件一览

| 类 | 组件 | 场景类型 |
|---|---|---|
| 画面（三维） | 卦象生长、爻高亮、爻变、八卦盘 | `hexagram` `morph` `wheel` |
| 画面（二维示意图） | 上下卦分解、爻位标尺、爻关系线、错综对照 | `trigrams` `ruler` `relations` `cuozong` |
| 文字 | 经文竖排卡、爻题爻辞自动带出、金句印章、边界卡、预告卡、注疏对照卡、史例卡、六步进度轨（精讲） | `quote` `text` `hook` `principle` `boundary` `outro` `commentary` `story` |
| 音频 | 旁白声部、引文声部、读音表 | `voice` `voiceName` `pronounce` |
| 小篆 | 片名、卦名、爻变卦名 | 自动 |

二维示意图共用 `src/ui/YaoDiagram.tsx`。爻位关系在 `src/data/relations.ts`，纯函数，与建卡脚本同一套规则。

## 文字与内容规范

- 经文只用数据表里的：`hexagrams.ts`、`yizhuan.ts`（由 `build_yizhuan.py` 解析、与 Kanseki 刻本逐句核对，异文表在 `data/yizhuan-variants.md`）。体例：`无咎` 用「无」、`于` 不用「於」、`凶` 不用「兇」、`為` 不用「爲」。
- 引用出处写清到卦和篇。
- 现代译注有版权，不整段照搬；国学梦只取观点。
- 不做占卜算命、改运化解（校验脚本会拦）。
- 发布时简介末尾加：`篆书字体：崇羲篆体（王心怡、季旭昇，CC BY-ND 3.0 TW）`。
- 详细规范见 [content-guide.md](content-guide.md)。
