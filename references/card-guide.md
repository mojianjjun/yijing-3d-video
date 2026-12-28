# 爻卡：把资料库压成一张纸

每一爻一张卡，是整条流水线的知识底座：**没审过的卡不写剧本。** 全书 386 张。

## 流程

```
资料库 ──build_cards.py──▶ 原始材料包 _raw/HHH-K.json ──AI 压卡──▶ 卡片 HHH-K.json ──人审──▶ status: approved ──▶ 写剧本
          （确定性定位）      六家注文原文 + 经传 + 爻位          （按本文规范）                              （原则、边界、史例从这里取）
```

```bash
python <技能>/tools/build_cards.py 1 1-6        # 乾卦六爻的原始材料包
python <技能>/tools/build_cards.py 1-2 all      # 乾坤两卦
python <技能>/tools/build_cards.py all          # 全书（只切材料，不压卡）
```

## 卡片字段

| 字段 | 内容 | 规则 |
|---|---|---|
| `id` `hex` `yao` `hex_name` `yao_name` | 编号与名称 | 从材料包照抄 |
| `jing` | 爻辞、小象、相关文言段、彖传（仅初爻带） | 从材料包照抄，**繁体，不改字** |
| `position` | 当位、得中、应、乘承、错卦综卦 | 程序算好，照抄 |
| `readings[]` | 历代读法：`book` `author` `quote` `gist` `stance` | 每家一条；**quote 必须是材料包里逐字存在的原文**；《周易正义》是两个人，`author` 只能写「王弼」或「孔颖达」，材料包里以〔王弼注〕〔孔颖达疏〕为界，两人的话各记一条、不得混署（≤ 30 字，无标点的书由你断句）；`gist` 一句白话（≤ 25 字）；`stance` 用两三个字概括立场（如「位置决定」「主动修养」「环境险恶」） |
| `history[]` | 史例：`person` `story` `source` | 只收材料里**明文出现**的人物故事；`story` ≤ 30 字；`source` 写书名 |
| `tension` | 分歧看点 | 一两句：各家在哪里读得不一样。没有分歧就写「诸家一致」并说明 |
| `modern_gist` | 现代白话一句 | 国学梦卦故事页的**观点**，不抄原句 |
| `principles[]` | 原则候选 3 条：`title` `line` `basis` | 给短视频用的现代决策原则；`title` ≤ 15 字，`line` ≤ 30 字（这是能直接当口播的句子）；`basis` 写它来自哪家读法 |
| `boundary` | 边界：`title` `line` | 这条原则**什么情况下不适用**；必须成立，不能是空话。`line` ≤ 40 字（与剧本口播上限一致；写剧本时再压到 30 字以内） |
| `story_candidates[]` | 可上屏的史例：`person`（**繁体**）`line`（≤ 20 字） | 给 `story` 场景用；没有就空数组 |
| `risks[]` | 存疑 | 异文、各家矛盾、AI 拿不准的地方，逐条写；没有就空数组 |
| `review` | `{"status": "unreviewed"}` | 状态由 `tools/review_cards.py` 管理：交叉审通过 → `ai-approved`；人工抽审通过 → `approved`；有严重问题 → `rework`。不要手改 |

## 压卡纪律

1. **只写材料包里有的东西。** 不凭记忆补注文、不编史例、不加材料里没有的注家。
2. **quote 逐字可查。** 每条 `quote` 必须能在材料包的 `excerpts[].text` 里原样找到（无标点的书允许加标点，但字不能变）。
3. **原则不是鸡汤。** 三条候选要互相不同、都能落到一个具体处境；每条注明来自哪家读法。
4. **分歧是重点。** `tension` 是整张卡最值钱的地方：朱熹讲位置、程颐讲修养、王弼讲环境，这种差别要写出来。
5. **版权。** 国学梦只取观点；史例用自己的话讲史实。
6. **拿不准就写进 `risks`**，不要硬下结论。

## 审核：机器验收 → 独立 AI 交叉审 → 人工抽审

1. **机器验收**：`python tools/verify_cards.py`，不过的卡不进下一环。
2. **独立 AI 交叉审**：`python tools/review_cards.py plan` 生成提示词，派一个没参与写卡的子代理去审；审完 `review_cards.py apply` 回写状态。有严重问题的卡退回重做，最多两轮。
3. **人工抽审**：每卦抽 1 张（约 3 分钟），看下面三件事，没问题就 `python tools/review_cards.py approve <卡号>`。

### 抽审看三件事

1. **三家读法有没有歪**：抽一条 `quote`，到材料包里找原句对一下。
2. **史例对不对**：`history` 里的人和事是不是材料里真有。
3. **看点是不是真的**：`tension` 说的分歧，各家原文是否确实如此；`principles` 里有没有鸡汤。

审完把 `review.status` 改成 `approved`，在 `notes` 里写一句结论；有问题的改 `status: rework` 并写明哪里要重做。
