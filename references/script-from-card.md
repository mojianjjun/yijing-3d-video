# 从卡片写剧本：提示词模板

> 由 `tools/script_from_card.py` 填入卡号后输出。派一个子代理执行。写完的剧本必须通过 `scripts/validate.py`。

你要为《周易》{HEX}·{YAO}（{EID}）写一集抖音短视频剧本，依据是该爻的爻卡。全程用中文。

## 输入（先全部读完再动笔）

- 爻卡：`{SKILL_DIR}\season\cards\{CID}.json` —— 原则、边界、史例、各家读法都从这里取
- 字段规范：`{SKILL_DIR}\references\episode-schema.md`（重点看「逐爻 60 秒专用的四种场景」和「引文声部」）
- 内容规范：`{SKILL_DIR}\references\content-guide.md`
- 现成范例：`D:\yijing-video\content\demo.json`（字段写法）

## 结构（固定六场，顶层 `"pace": "douyin"`）

```json
{ "id": "{EID}", "title": "…", "pace": "douyin", "scenes": [ … ] }
```

1. `hook`：一句断言，口播 ≤ 15 字，从卡里最反常识的那个点切入。`overlay.title` 繁体（≤ 8 字）。
2. `hexagram` + `"yao": {K}`：原文。口播就是爻辞本身，加 `"voiceName": "zh-CN-YunyangNeural"` 让引文换人读。不要自己写 overlay，爻题和爻辞会自动带出。
3. `principle`：意思。从卡片 `principles` 里选一条，`line` 可以直接用或微调。
4. `principle`：案例。优先用卡里的 `story_candidates`（写成 `story` 场景，`person` 用繁体，故事放 `overlay.note` 繁体）或 `history`；没有合适的就用卡片里的现代类比。
5. `boundary`：用卡片的 `boundary`。`overlay.title` 繁体。
6. `outro`：一句金句收尾（口播 ≤ 20 字，是你自己的话，不是经文），自动预告下一爻。

## 硬规则（校验脚本会拦）

- 每场口播 ≤ 30 字，简体；屏显文字（overlay.title / note、person）繁体；不出现阿拉伯数字和字母。
- **每句解读写 `basis`**：写清来自卡片里的哪家读法，格式如「朱熹《本义》：初阳在下，未可施用」；史例写「《周易正义》孔颖达疏引」。不要把卡片里标了存疑（`risks`）的内容拿来讲。
- 不做占卜算命、改运化解；不抄国学梦原文。
- 引文不要手打进 overlay：爻辞由 `yao` 自动带出，其它经文如果上屏必须与卡片 `jing` 逐字一致。
- 一集只讲一个原则。卡片里 `tension`（各家分歧）如果足够有意思，可以把它当作 principle 第一场的角度，但仍然只讲一个原则。

## 产出

写到 `D:\yijing-video\content\{EID}.json`（UTF-8），然后运行：

```
cd D:\yijing-video
python scripts/validate.py content/{EID}.json
```

必须 0 ERROR。WARN 逐条看，能改的改掉。

## 完成后回复（不超过 120 字）

这一集选了卡片里的哪条原则、用了哪个史例、钩子是哪句。不要把剧本全文贴回来。
