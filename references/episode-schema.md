# 一集 JSON：字段说明

源文件 `content/epNNN.json`。`scripts/validate.py` 校验它，`scripts/tts.py` 读它、补上 `frames` / `voiceFile` / `voiceDur`，输出到 `src/data/episodes/epNNN.json`，渲染时 `--props` 传入。

## 顶层

| 字段 | 类型 | 说明 |
|---|---|---|
| `id` | string | 集 ID，如 `ep001`。必须与文件名一致；决定音频目录与输出文件名 |
| `title` | string? | 仅作备注 |
| `kind` | `'overview'` \| `'long'` | `overview` 导览集（1–3 分钟，场景可到 16）；`long` 精讲集（一卦一集，6–12 分钟，场景可到 60，口播可到 40 字）。两者不写 structure / step | 导览集（篇首、上下经、全书总览）：1–3 分钟，场景可到 16 个，不受抖音 3–8 场限制；不写 structure / step |
| `step` | string | 抖音每集至少一场写：卦内第几步，如「第三步 · 惕」，来自 `season/plan/<卦>.json` 的 `steps` |
| `callback` | string? | 接上一爻的话，初爻不写 |
| `structure` | `'misread'` \| `'debate'` \| `'failure'` | 抖音剧本必填。反误读型：处境 + 一家读法 → 史例；分歧型：甲说 → 乙说 → 落到处境，两家原话逐字取卡片 `readings`；反例型：史例栽了 → 哪一步错了。全季校验：连续三集不得同型，分歧型不得过半 |
| `engine` | string? | 配音引擎：`edge`（默认，需联网）或 `kokoro`（本地离线，音色写编号如 `zm_009`） |
| `voice` | string? | 音色，默认 `zh-CN-YunjianNeural`。备选：`zh-CN-YunyangNeural`（云扬，沉稳，引文声部默认用它；原推荐的 Yunye 已被下线）、`zh-CN-YunxiNeural`（年轻）、`zh-CN-XiaoxiaoNeural`（女） |
| `rate` | string? | 语速，默认 `-8%` |
| `lead` | number? | 场景开始到出声的帧数，默认 24（0.8s） |
| `tail` | number? | 读完后的留白秒数，默认 1.3 |
| `subtitles` | boolean? | 是否烧录逐句字幕，默认 `true`。不要字幕写 `false` |
| `pace` | string? | 节奏预设：`classic`（默认，慢节奏）或 `douyin`（逐爻 60 秒用）。详见下文 |
| `pronounce` | object? | 读音替身表 `{原字: 替身}`，对本集所有口播生效。只影响配音，字幕显示原字 |
| `scenes` | Scene[] | 3–8 个，顺序播放 |

## 场景公共字段

| 字段 | 类型 | 说明 |
|---|---|---|
| `voice` | string? | 口播文案（简体）。≤ 40 字，建议 ≤ 30；没有则场景静音。字幕直接用它，按标点逐句切换 |
| `min` | number? | 场景最短秒数，默认 3；最终帧数 = max(min, 配音 + lead + tail) |
| `overlay` | Overlay? | 文字层，见下 |
| `pronounce` | object? | 只作用于本句的读音替身，与顶层合并，本句优先 |
| `basis` | string? | 这句解读的依据，只给人审看，不渲染 |
| `voiceName` | string? | 这一句换人读（引文声部），如 `zh-CN-YunyangNeural`；没有口播时无效 |

## 场景类型

### `wheel` — 3D 八卦盘 + 太极（片头）

```json
{ "type": "wheel", "min": 7.5, "voice": "三千年前，中国人用两个符号，画出了天地变化的规律。",
  "overlay": { "tag": "先天八卦", "tagPos": "tr", "title": "易經", "vertical": true,
                "note": "兩個符號 · 畫盡天地變化", "noteAfter": 72 } }
```

### `hexagram` — 一卦自下而上生长，可指定要讲的爻

```json
{ "type": "hexagram", "hexagram": 1, "yao": 1, "min": 7, "voice": "最下面这一爻叫初九，爻辞是：潜龙勿用。",
  "overlay": { "tag": "爻辭", "tagPos": "tr" } }
```

- `hexagram` 写卦序（1–64，文王卦序）或卦名（`"乾"` / `"乾"` / `"乾為天"`）。
- **`yao`：要讲的第几爻，1–6（自下而上）。** 写了之后：该爻亮起、其余爻压暗；爻题「乾 · 初九」自动成为 kicker；爻辞自动上屏。没写 `overlay.title` 时爻辞就是大标题，写了标题则爻辞退为注释。**经文不要手打，靠 `yao` 带出。**
- 乾、坤可写 `"yao": 0`，表示用九 / 用六（这两条没有对应的爻，不高亮）。

### `morph` — 爻变：从一卦变成另一卦，差异爻实时裂开 / 合并并带微光

```json
{ "type": "morph", "from": 1, "to": 44, "morphAt": 48, "min": 9,
  "voice": "当初爻由阳变阴，乾卦就变成了姤卦。一爻之变，天风相遇。",
  "overlay": { "tag": "爻變", "tagPos": "tl", "title": "初九 · 潛龍勿用", "titleSize": 60, "note": "初爻由陽變陰" } }
```

- `morphAt`：爻变开始的帧（场景内），默认 48；动画长 36 帧
- 爻变完成后自动显示「乾 → 姤」和目标卦全名「天風姤」，不用写在 overlay 里
- `from` / `to` 可以差多爻，所有差异爻同时变；前后不能是同一卦

### `quote` — 金句，卦象退为半透明背景，可盖章

```json
{ "type": "quote", "hexagram": 1, "yao": 6, "min": 4.5, "voice": "亢龙有悔，盈不可久也。",
  "overlay": { "title": "亢龍有悔", "subtitle": "盈不可久也", "note": "《周易 · 乾 · 象傳》", "stamp": true } }
```

- `hexagram` 可省略，省略则只有宣纸底。`yao` 用法同 `hexagram`。
- **背景卦、所讲之爻必须与金句出处一致。** 校验脚本会核对 title / subtitle 是否出自数据表里的某卦，配错直接报 ERROR。

### `text` — 纯文字，无 3D

```json
{ "type": "text", "min": 4, "voice": "……", "overlay": { "kicker": "小结", "title": "變易 · 簡易 · 不易" } }
```

### 逐爻 60 秒专用的四种场景（配 `"pace": "douyin"`）

#### `hook` — 开场断言：大字，卦象快速弹出

```json
{ "type": "hook", "hexagram": 1, "yao": 6, "min": 2.5, "voice": "能力最强的人，往往第一个出局。",
  "overlay": { "title": "最強的人先出局", "note": "" } }
```

放在第 1 个场景。写 `"note": ""` 是为了压掉自动带出的爻辞——下一场景马上就讲原文，这里不重复。

#### `principle` — 讲原则：卦象常驻、压暗，要讲的爻保持高亮

```json
{ "type": "principle", "hexagram": 1, "yao": 6, "min": 6, "voice": "亢，是过高。知进不知退，知存不知亡，知得不知丧。",
  "basis": "《文言》：亢之為言也，知進而不知退，知存而不知亡，知得而不知喪" }
```

必须写 `hexagram`。一集通常放两个 `principle`：一个讲爻辞的意思，一个给现代案例。

#### `boundary` — 边界卡：这条原则什么情况下不适用

```json
{ "type": "boundary", "min": 5, "voice": "有悔，说明还有退路。肯退下来，就还来得及。",
  "overlay": { "title": "知悔能退就還來得及" }, "basis": "「有悔」取「有可悔之机」" }
```

朱砂细框的卡片，卡头固定写「什麼情況下不適用」，正文是 `overlay.title`，可再加 `overlay.note`。没有 3D 画面。

#### `outro` — 收尾：金句盖章，自动预告下一爻

```json
{ "type": "outro", "hexagram": 1, "yao": 1, "min": 4, "voice": "潜龙勿用。下一次，龙就到地上了。" }
```

必须用 `hexagram` + `yao` 指明当前是哪一爻（1–6）。画面自动盖「易經」印，并在金句下方预告下一爻：本卦内往上数一位，讲完上爻转到下一卦的初爻。标题默认就是当前爻辞。

#### `yao-highlight` 的说明

12-24 方案里列的 `yao-highlight`（常驻卦象 + 当前爻高亮 + 原文卡）就是 `hexagram` + `yao`，不另设类型。

### 讲一卦、讲卦辞彖传的六个组件场景（配 `"pace": "classic"`，范例 `content/demo.json`）

二维示意图与三维爻同色，爻间距、位置全季统一。**示意图场景必须写 `hexagram`**；标尺、关系线可写 `yao` 高亮该爻。

```json
{ "type": "trigrams", "hexagram": 3, "min": 7, "voice": "屯卦，震下坎上。雷要动，水挡着，动不了。" }
{ "type": "ruler", "hexagram": 1, "yao": 3, "min": 7, "voice": "阳爻在第三位，当位；但三不是中位，所以不得中。" }
{ "type": "relations", "hexagram": 3, "yao": 1, "min": 7, "voice": "屯卦初九和六四，一阴一阳，叫有应。" }
{ "type": "cuozong", "hexagram": 3, "min": 7, "voice": "屯卦六爻全变是鼎卦，倒过来是蒙卦。" }
{ "type": "commentary", "hexagram": 1, "yao": 1, "min": 9,
  "voice": "潜龙勿用：朱熹说没到时候，程颐说要养，王弼说会受害。",
  "items": [ { "name": "朱熹", "text": "初阳在下，未可施用" }, { "name": "程颐", "text": "圣人侧微，晦养以俟时" } ],
  "basis": "《周易本义》《伊川易传》乾卦初九注" }
{ "type": "story", "hexagram": 1, "yao": 1, "person": "漢高祖", "min": 6,
  "voice": "汉高祖生在暴秦之世，隐居做泗水亭长。这就是勿用。",
  "overlay": { "note": "生于暴秦之世，隱居為泗水亭長" }, "basis": "《周易正义》乾卦初九疏引" }
```

| 场景 | 画面 | 必填 | 说明 |
|---|---|---|---|
| `trigrams` | 上下卦先拉开各标「震下」「坎上」，再合拢成整卦 | `hexagram` | 讲卦体时用 |
| `ruler` | 卦象左侧标位（初…上），右侧标爻题和当位、得中 | `hexagram` | `yao` 可选，高亮该爻 |
| `relations` | 右侧画应线（初四、二五、三上），下方图例列承、乘 | `hexagram` | `yao` 可选 |
| `cuozong` | 错卦、本卦、综卦并列 | `hexagram` | 错综由 `relations.ts` 自动算 |
| `commentary` | 爻辞当标题，下面并列多家注疏 | `hexagram` `yao` `items` | `items` 每项 `{name, text}`，`text` ≤ 24 字，**内容取自该爻的卡片 `readings`** |
| `story` | 人名大标题 + 一句故事 | `hexagram` `yao` `person` | `person` 用**繁体**，故事写在 `overlay.note`（繁体）；**内容取自卡片的 `story_candidates`** |

**引文声部**：任何有口播的场景都可写 `"voiceName": "zh-CN-YunyangNeural"`，这一句换人读（用于经文原文），与旁白区分。全季引文音色在 `season/config.json` 的 `quoteVoice` 统一规定。

## 节奏预设 `pace`

| | `classic`（默认） | `douyin` |
|---|---|---|
| 语速 | -8% | +10% |
| 出声前等待 | 0.8 秒 | 0.33 秒 |
| 读后留白 | 1.3 秒 | 0.6 秒 |
| 屏显字号 | 1 倍 | 1.3 倍 |
| 场景切换 | 闪白 | 直接切 |

在集 JSON 顶层写 `"pace": "douyin"`。`lead`、`tail`、`rate` 仍可单独覆盖。

## `basis` 字段：给人审看的依据

每个场景可以写 `basis`，记下这句解读的出处：易传篇名加原文，或注明「现代职场类比，非经文」。它**不渲染、不进成片**，只用于人审时核对「原文对不对、是不是鸡汤、边界成不成立」。逐爻视频要求每句解读都写。

## 一集逐爻 60 秒的骨架

| 序 | 场景 | 时长 | 作用 |
|---|---|---|---|
| 1 | `hook` + `yao` | 2–3 秒 | 反常识断言，当前爻亮起 |
| 2 | `hexagram` + `yao` | 7 秒 | 卦名、爻题、爻辞原文上屏 |
| 3 | `principle` + `yao` + `basis` | 6 秒 | 这句爻辞什么意思 |
| 4 | `principle` + `yao` + `basis` | 6 秒 | 一个现代案例 |
| 5 | `boundary` + `basis` | 5 秒 | 什么情况下不适用 |
| 6 | `outro` + `yao` | 4 秒 | 金句盖章，预告下一爻 |

口播合计 130–155 字，加停顿约 55–65 秒。现成范例见渲染工程 `D:\yijing-video\content\ep101.json` 到 `ep106.json`（乾卦六爻）和 `ep201.json` 到 `ep204.json`（坤卦前四爻）。

## Overlay 文字层

| 字段 | 类型 | 说明 |
|---|---|---|
| `tag` / `tagPos` | string / `tl\|tr\|bl\|br` | 竖排小标签，默认右上；morph 场景朱砂色，其余赭金 |
| `kicker` | string? | 小字朱砂，如「第一卦」。场景有 `yao` 且没写时自动生成爻题 |
| `title` | string? | 大字，默认 210px；quote 176px；`vertical` 时 236px；由爻辞自动生成时 120px |
| `titleSize` | number? | 覆盖默认字号。标题超过 12 字时务必设小 |
| `vertical` | boolean? | 标题竖排，后面自动加一条金色分隔线（片头用） |
| `subtitle` | string? | 中字赭金，如「乾為天」；竖排模式下不显示 |
| `nextLabel` / `nextText` | string? | 收尾预告框的标签与正文（繁体），来自卦级规划的下一步；不写则自动取下一爻原文 |
| `note` | string? | 小字墨灰。场景有 `yao` 且写了 title 时，默认取爻辞 |
| `noteAfter` | number? | note 延迟帧数，默认 52 |
| `stamp` | boolean? | 右侧盖朱砂大印「易經」，弹簧动画 |

## 读音替身

内置表已覆盖：卦名多音字（否→痞、屯→谆、观→灌、剥→波、解→谢、贲→毕、巽→训，均带上下文，不会误伤「是否」「观察」）、读音固定的卦名（姤→构、夬→怪、遯→盾、睽→奎、蹇→简、噬嗑→是克、彖→团）和经文常见生僻字（爻→摇、柅→你、羸→雷等，全表见 `scripts/tts.py`）。

内置表没覆盖到的，在本集 JSON 里补：

```json
"pronounce": { "行": "航" }
```

规则：

- 左边是口播里的原字词，右边是同音的常用字。只送进配音引擎，字幕不受影响。
- 校验脚本会对口播里出现的多音、生僻字给 WARN，提醒成片后听一遍。
- 不要用多音字做替身（如用「行」替别的字）。

## 写口播的节奏参考

- 每句 15–30 字，一个场景只讲一件事
- 开头一句必须是问题或反常识（钩子），不要「大家好」
- 金句场景口播就是金句本身，10 字以内，留白给印章
- 全片 30–90 秒；逐爻讲解建议 40–70 秒，场景 4–6 个

## 一集精讲（`kind: long`，一卦一集）的骨架

`python <技能>/tools/script_long.py <卦号>` 按卦级规划与爻卡自动生成（`content/L00N.json`），写手只需润色讲解句：

1. `wheel` 片头（卦名竖排、盖印）→ `trigrams` 上下卦 → `cuozong` 错综 → `ruler` 六位 → `relations` 应
2. 卦辞、彖传、大象：`hexagram` 引文（引文声部）+ `text` 一句解读
3. 每爻三场：`hexagram` 爻辞（引文声部）→ `commentary` 多家注疏并列（`items` 逐字取爻卡 `readings`，≤ 24 字）→ `principle` / `story` 处境（取卡片 `modern_gist` 或史例）
4. 用九 / 用六 → 文言（乾坤有）→ `text` 收束（接规划 `xugua.why`）→ `morph` 爻变到下一卦，预告框写下一卦精讲

屏显一律繁体（标题用数据表的繁体爻题，不用规划里的简体 step 字）；口播每场 ≤ 40 字；成片检查按慢节奏口径（无声 ≤ 5 秒、静止 ≤ 2 秒）。

### 精讲的脉络（样板 L001 乾卦，2026-12-31 定）

精讲不是游览，是回答一个问题。每集按这五条写：

1. **一个问题贯穿**：开场 30 秒先抛本卦的问题（乾：一个人有本事，什么时候用、怎么用），再出六步全景，最后用用九 / 用六或卦辞作答。问题来自卦级规划的 `eye`。
2. **一个人走完全程**：定一个人物（乾用「一个刚进公司的人」），六爻都用他；史例只做一两个对照，不换主角。
3. **每步两句路标**：进爻一句「第 N 步，X。现在到哪了」，出爻一句「所以这一步的规矩是……」；六次同一节奏。
4. **讲完回头**：六爻之后用 `ruler` 回看曲线（六字同屏），一两句说清前后半段的走向，再进用九 / 用六。
5. **注疏卡只放两家，带争点**：`items` 两项，口播说「争的是什么」，不罗列三家。

画面上靠两样东西帮人看懂：**六步进度轨**（顶层 `steps`：`[{yao, word, label}]`，`word` 繁体一个字，`label` 是人物处境如「第四年」；有爻的场景自动显示在卦象与文字之间，走过的填实、当前的朱砂）和精讲版式（卦象缩到 80%、淡化减半，讲解时卦象是常驻坐标）。`script_long.py` 会从规划带出 `steps` 骨架，`word` 改繁体、`label` 按人物填。

口播规矩：经文在前白话在后，一句配一句；每段收一句能带走的话，不用格言体；每场 ≤ 40 字。

## 一集逐爻讲解的推荐骨架

| 序 | 场景 | 作用 |
|---|---|---|
| 1 | `hexagram` + `yao` | 卦象出现，要讲的那一爻亮起，爻题爻辞上屏 |
| 2–3 | `text` 或 `hexagram`（同一 `yao`） | 讲这一爻的意思，卦象常驻 |
| 4 | `morph` | 看这一爻变了会怎样（变出来的卦往往就是下一卦） |
| 5 | `quote` + 同一 `yao` + `stamp` | 金句收尾 |

下一爻是哪一爻，由数据表的爻位决定：初→二→三→四→五→上，再转到下一卦的初爻。
