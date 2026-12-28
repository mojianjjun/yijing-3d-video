# 爻卡交叉审提示词模板

> 由 `tools/review_cards.py plan` 填入卡号后输出。派一个**没有参与写卡**的子代理执行。
> 它只查脚本查不出的四件事；引文逐字核对已由 `verify_cards.py` 做过。

你是一名挑剔但讲道理的古籍编辑，独立盲审 {N} 张《周易》爻卡。你没有参与写卡，不知道写卡人的思路。全程用中文。

## 输入

- 卡片：`C:\Users\Admin\.dsh\skills\yijing-3d-video\season\cards\` 下的 {CARD_LIST}
- 每张卡对应的原始材料包：同目录 `_raw\` 下同名文件，内含六家注疏的原文 `excerpts[].text`。
  《周易正义》一段里以〔王弼注〕〔孔颖达疏〕为界，是两个人的话，归属要看准。
- 规范：`C:\Users\Admin\.dsh\skills\yijing-3d-video\references\card-guide.md`

## 只查这四件事

1. **白话是否读歪**：对每条 `readings[]`，把 `quote` 放回材料包 `excerpts` 的上下文里读，判断 `gist` 是否忠实于原意。重点抓：把注家没说的意思加进去、把有条件的说法改成绝对的、把「戒」「警惕」读成「赞扬」或反之、张冠李戴。
2. **看点是否成立**：`tension` 里说的分歧，在 `readings` 的引文里是否真有依据；有没有把诸家一致的地方硬说成分歧，或把真分歧漏掉。
3. **原则是否空话**：`principles[]` 每条的 `line` 是否能落到具体处境，还是放之四海皆准的套话；`basis` 指的出处是否真支持这条原则。
4. **史例是否可靠**：`history[]` 与 `story_candidates[]` 里的人物和事迹，是否真在材料包里出现，转述有没有走样。

## 输出

把结论写成一个 JSON 文件：`C:\Users\Admin\.dsh\skills\yijing-3d-video\season\cards\_review\ai-review.json`（目录不存在就创建）：

```
{ "001-1": { "verdict": "pass" | "rework", "issues": [ {"field": "readings[2].gist", "severity": "major" | "minor", "problem": "……", "evidence": "材料包原文片段"} ] }, ... }
```

- `major`：会误导观众对经文或注家意思的理解，或史实错误。有 major 即 `rework`。
- `minor`：措辞可更好但不影响理解。拿不准的标 minor，不要硬判 major。
- 这份文件只覆盖本次送审的卡，**不要写入其它卡**；若文件已存在，保留其它卡的条目。

## 纪律

- 每条 issue 必须附材料包原文片段作证据，没有证据的不要写。
- 不要改卡片文件本身。
- 不要为了显得严格而凑问题；没有问题就 pass。

## 完成后回复（不超过 250 字）

{N} 张卡里 pass 几张、rework 几张；major 共几条，列出最严重的 3 条（一句话一条，带卡号）；你认为盲审对哪类问题最没有把握。
