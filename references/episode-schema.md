# 一集 JSON：字段说明

源文件 `content/epNNN.json`，`scripts/tts.py` 读它、补上 `frames` / `voiceFile`，输出到 `src/data/episodes/epNNN.json`，渲染时 `--props` 传入。

## 顶层

| 字段 | 类型 | 说明 |
|---|---|---|
| `id` | string | 集 ID，如 `ep001`。决定音频目录与输出文件名 |
| `title` | string? | 仅作备注 |
| `voice` | string? | edge-tts 音色，默认 `zh-CN-YunjianNeural`。备选：`zh-CN-YunyeNeural`（沉稳）、`zh-CN-YunxiNeural`（年轻）、`zh-CN-XiaoxiaoNeural`（女） |
| `rate` | string? | 语速，默认 `-8%` |
| `lead` | number? | 场景开始到出声的帧数，默认 24（0.8s） |
| `tail` | number? | 读完后的留白秒数，默认 1.3 |
| `scenes` | Scene[] | 4–6 个，顺序播放 |

## 场景公共字段

| 字段 | 类型 | 说明 |
|---|---|---|
| `voice` | string? | 口播文案（简体）。没有则场景静音 |
| `min` | number? | 场景最短秒数，默认 3；最终帧数 = max(min, 配音 + lead + tail) |
| `overlay` | Overlay? | 文字层，见下 |

## 场景类型

### `wheel` — 3D 八卦盘 + 太极（片头）

```json
{ "type": "wheel", "min": 7.5, "voice": "三千年前，中国人用两个符号，画出了天地变化的规律。",
  "overlay": { "tag": "先天八卦", "tagPos": "tr", "title": "易經", "vertical": true,
               "note": "兩個符號 · 畫盡天地變化", "noteAfter": 72 } }
```

### `hexagram` — 一卦自下而上生长

```json
{ "type": "hexagram", "hexagram": 1, "min": 7.5, "voice": "乾卦，六爻皆阳……",
  "overlay": { "kicker": "第一卦", "title": "乾", "subtitle": "乾為天", "note": "六爻皆陽 · 天中有天" } }
```

`hexagram` 可写卦序 `1`（文王卦序）或卦名 `"乾"` / `"乾"`。

### `morph` — 爻变：从一卦变成另一卦，差异爻实时裂开/合并并带微光

```json
{ "type": "morph", "from": 1, "to": 44, "morphAt": 48, "min": 9,
  "voice": "当初爻由阳变阴，乾卦就变成了姤卦。",
  "overlay": { "tag": "爻變", "tagPos": "tl", "title": "初九 · 潛龍勿用", "titleSize": 60, "note": "初爻由陽變陰" } }
```

- `morphAt`：爻变开始的帧（场景内），默认 48；动画长 36 帧
- 文字层会在爻变完成后自动显示「乾 → 姤」和目标卦全名「天風姤」，不用写在 overlay 里
- `from`/`to` 可以差多爻，所有差异爻同时变

### `quote` — 金句，卦象退为半透明背景，可盖章

```json
{ "type": "quote", "hexagram": 44, "min": 4.5, "voice": "亢龙有悔，盈不可久也。",
  "overlay": { "title": "亢龍有悔", "subtitle": "盈不可久也", "note": "《周易 · 乾 · 文言》", "stamp": true } }
```

`hexagram` 可省略，省略则只有宣纸底。

### `text` — 纯文字，无 3D

```json
{ "type": "text", "min": 4, "voice": "……", "overlay": { "kicker": "小结", "title": "變易 · 簡易 · 不易" } }
```

## Overlay 文字层

| 字段 | 类型 | 说明 |
|---|---|---|
| `tag` / `tagPos` | string / `tl|tr|bl|br` | 竖排小标签，默认右上；morph 场景朱砂色，其余赭金 |
| `kicker` | string? | 小字朱砂，如「第一卦」 |
| `title` | string? | 大字，默认 210px；quote 176px；`vertical` 时 236px 竖排 |
| `titleSize` | number? | 覆盖默认字号 |
| `vertical` | boolean? | 标题竖排，后面自动加一条金色分隔线（片头用） |
| `subtitle` | string? | 中字赭金，如「乾為天」；竖排模式下不显示 |
| `note` | string? | 小字墨灰 |
| `noteAfter` | number? | note 延迟帧数，默认 52 |
| `stamp` | boolean? | 右侧盖朱砂大印「易經」，弹簧动画 |

## 写口播的节奏参考

- 每句 15–30 字，一个场景只讲一件事
- 开头一句必须是问题或反常识（钩子），不要"大家好"
- 金句场景口播就是金句本身，10 字以内，留白给印章
- 全片 30–60 秒；64 卦逐卦讲解建议 45–90 秒，场景 5–7 个
