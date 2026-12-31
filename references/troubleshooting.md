# 排错

## 渲染前校验报 ERROR，配音没生成

`python scripts/validate.py content/epNNN.json` 看完整列表，逐条改。常见：

| 报错 | 怎么改 |
|---|---|
| `title「…」出自 乾，但背景卦配的是 姤，不一致` | 金句的背景卦改成它真正出自的那一卦；如果同一句在多卦出现，加 `yao` 指明是哪一爻 |
| `屏显 title「…」含简体字` | 屏显改繁体。口播保持简体不动 |
| `口播含阿拉伯数字或字母` | 改成汉字，书名号、朝代名同理 |
| `口播含合规红线词` | 删掉占卜、算命、改运类表述 |
| `爻变前后是同一卦` | `from` 和 `to` 换成不同的卦 |
| `找不到卦「…」` | 用 1–64 的卦序，或数据表里的卦名（繁体、简体、全名均可） |
| `id「…」与文件名「…」不一致` | 改 `id` 或改文件名 |
| `yao 只能用在带 hexagram 的 hexagram / quote 场景` | `yao` 不能写在 `morph` / `text` / `wheel` 场景上 |

WARN 不阻塞出片，但成片后要处理：「口播 N 字建议不超过 30」「title 过长请设 titleSize」「含多音或生僻字，请听一遍」。

## 配音和我改的文案对不上

旧版（v1.0）的配音文件名不带指纹，改字后不会重配。v1.1 起文件名带「文案 + 音色 + 语速」指纹，重跑 `tts.py` 即自动重配改过的句，没改的复用。如果是从旧工程迁过来的，把 `public/audio/<id>/` 下的 `01.mp3` 这类无指纹文件删掉再跑。

## edge-tts 报 `NoAudioReceived` 或 `ConnectionClosedBeforeAudio`

- **偶发限流**：`scripts/tts.py` 已内置 5 次重试，等 10 秒重跑即可。
- **某一个音色连续 5 次都失败、别的音色正常**：这个音色被微软下线了。2026-12-28 实测 `zh-CN-YunyeNeural`（云野）已不可用，引文声部改用 `zh-CN-YunyangNeural`（云扬）。排查办法：直接用 `edge_tts.Communicate('测试', 音色).save('_t.mp3')` 逐个试，能出文件的就可用。
- **合成失败不会留半截文件**：脚本先写 `.part`，成功才改名。如果看到 `ffprobe: Invalid argument`，是旧版本留下的坏缓存，删掉 `public/audio/<集>/` 里那一个 mp3 再重跑。

| 验收报「依据引文不在本卡读法或经传里」

原则或边界的 `basis` 里「」引的句子，在本卡 `readings` 的 quote、`story_detail` 的 quote、经传全文里都找不到。两种改法：把引文换成本卡 readings 里能支撑这条原则的句子（优先）；或把对应 reading 的 quote 换成材料包里那句（≤ 30 字，逐字）。都没有就改成不带引号的概括并注明出处。

| 批量出片报「失败 N 集」但日志正常 |

旧版 `Start-Process` 不缓存句柄读不到退出码，已修；每集日志在 `out/_<id>.log`、`out/_<id>.out`，看 `✗` 行。

## 全季校验报「没有卦级规划 season/plan/00N.json」

先 `python <技能>/tools/plan_hex.py new N` 生成骨架，把 `eye`、`steps`、`xugua.why`、`strong` 填上，`check N` 过了再写剧本。规划里的六步是整本书与单集之间的桥，别跳。

## 全季校验报「结构单一：连续三集都是 …」

同一结构型连发三集观众会腻。换一种：卡片 `tension` 有两家对立就改分歧型，史例有败亡就改反例型；都不合适就把中间那集改回反误读型。`python tools/script_from_card.py --force --structure=debate ep105` 可以指定结构重新生成提示词。

## 改了脚本想快速知道有没有改坏

`python <技能>/tools/selftest.py --fast`：1 秒内跑 15 条单元测试（归一化、读音表、校验规则、解析器）加两项秒级检查。FAIL 会直接点名是哪条规则、哪条测试。

## 成片检查报「有内容落在抖音界面遮挡区」

字幕、文字、印章伸进了抖音会盖住的区域。跑 `python <技能>/tools/safe_preview.py out/<集号>.mp4` 看红色区域里有什么。常见原因：改了 `theme.ts` 里的 `LAYOUT.douyin`、给场景写了很长的 `overlay.note`（会往下挤）、口播太长导致字幕换行。修完跑 `tools/selftest.py --visual` 确认六种场景的样张都还在安全区内。

## 成片检查报响度不在范围

`python scripts/normalize.py out/<集号>.mp4` 归一到 -16 LUFS。`make_episode.py` 和 `batch.ps1` 已经自动做；手工渲染的成片要自己跑一次。

## 校验提醒「口播含多音字」

读音表在 `scripts/pronounce_data.py`，配音和校验共用。被提醒的字是表里没有的：确认它在这句话里该怎么读，加一条 `(r"上下文", "替身")` 进表——左边是口播里的写法，右边只送进配音引擎，字幕不受影响。带上下文写（如「乘马」而不是单个「乘」），免得误伤现代词。

## 爻卡状态看不懂 / 写了剧本却被 season_check 拦下

`python <技能>/tools/review_cards.py status` 看每张卡的状态：`draft` 刚压出来还没审；`rework` 某一轮盲审退回了（`review.rework_round` 记是第几轮）；`ai-approved` 第一轮通过，还要走第二轮；`approved` 两轮独立盲审都过，可以写剧本。人工抽审是可选项，没有它也能放行。

| 现象 | 怎么办 |
|---|---|
| 报「爻卡状态是「none / draft」，没通过交叉审不能写剧本」 | 先建卡、过机器验收和交叉审。这是方案的硬规矩，不要绕 |
| 报「爻卡状态是「rework」」 | `review_cards.py rework <卡号>` 生成重做提示词，交回写卡的子代理 |
| 剧本被标成「旧稿」 | 它在 `config.json` 的 `legacy_scripts` 里。用卡片重写并通过交叉审后，把 id 从那里移除 |
| 交叉审提示词要怎么用 | 第一轮：`review_cards.py plan` 写出 `_review/prompt.md`，派一个没写卡的子代理，它写完 `ai-review.json` 后运行 `apply`。第二轮：`plan --round 2` 写出 `_review/prompt-r2.md`，再派一个**另一个**子代理（不许读第一轮结果），它写完 `ai-review-2.json` 后运行 `apply --round 2`。两轮都过才是 `approved` |

## 配音脚本报某个音色连续失败

先 `python scripts/tts.py content/epNNN.json --check` 确认是网络抖动还是音色被下线（单个音色 FAIL、别的 OK 就是下线）。被下线的音色不要再写进剧本；配音脚本会在主音色失败时告警并落到备用男声，看到 `WARN … 改用备用音色` 就说明这一集有句子换了人，成片检查时要听一遍。

## 改完东西不确定有没有改坏

`python <技能>/tools/selftest.py`，七项全绿才算完。视觉回归 FAIL 说明某个组件的画面和 `tests/golden/` 里的标准图不一样了：是有意的改动就 `--update-golden` 刷新标准图；不是有意的就查最近改了什么。

## 二维示意图的文字被画框裁掉，或两个标签叠在一起

示意图的横坐标以画布中线为基准：标注放在卦象左右 300px 以内，说明文字从画框内沿 90px 起排。改了爻间距 `GAP` 或文字大小后，先出该场景 90% 处一帧看右缘和底缘。不要给示意图用「随时间一直变大」的缩放，用 `useScale`（封顶 1.04 加轻微摆动），否则场景靠后的帧会越界，图例会被画布底边裁掉。

## 改了校验脚本，怎么确认它没被改坏

每次改 `scripts/validate.py` 或 `tools/season_check.py` 后做两件事：
1. 正向：`python scripts/validate.py content/ep101.json` 和 `content/demo.json` 都应是 0 ERROR 0 WARN；`season_check.py D:\yijing-video` 应报「全部一致」。
2. 反向：把 `tests/validate-should-fail.json` 复制成 `content/_neg.json` 跑一遍，应报出 8 类 ERROR（引文卦不一致、数字、红线词、简体、同一卦爻变、yao 越界、commentary 缺 items、story 缺 person）；跑完删掉 `_neg.json`。`season_check` 的反向做法：临时把某一集的 `pace` 和某个场景的 `hexagram` 改错，应各报一条，再改回来。

反向样例报不出新加的规则，说明规则没接上，不要只看正向全绿。

## 渲染报音频 404（`Could not find audio` / `Received a status code of 404`）

`--props` 指向的分镜文件里写的配音文件名，在 `public/audio/<id>/` 下不存在。原因通常是：分镜文件是旧的，配音已经按新文案重新生成。解决：重跑 `python scripts/tts.py content/<id>.json` 重新生成分镜，再渲染。`--props` 要指向 `src/data/episodes/` 下由 tts.py 生成的文件，不是 `content/`。

## PowerShell 脚本报「Unexpected token」或中文乱码

`.ps1` 文件必须带 UTF-8 BOM，Windows 自带的 PowerShell 5.1 才能正确解析中文。用编辑器或补丁工具改过 `scaffold.ps1`、`batch.ps1` 后要确认 BOM 还在：

```powershell
$b = [IO.File]::ReadAllBytes("scripts\scaffold.ps1"); $b[0] -eq 239   # True 表示 BOM 在
# 不在就补：
$x = [IO.File]::ReadAllText("scripts\scaffold.ps1", [Text.Encoding]::UTF8)
[IO.File]::WriteAllText("scripts\scaffold.ps1", $x, (New-Object Text.UTF8Encoding $true))
```

## 成片检查报 FAIL

| 项 | 含义 | 处理 |
|---|---|---|
| 时长不符 | 成片时长与分镜帧数之和对不上，误差超过 0.2 秒 | 通常是渲染了旧分镜，重新 `tts.py` 再渲染 |
| 最长静止超过 2 秒 | 有一段画面几乎不变（含持续到片尾的定格） | 看联系表定位是哪个场景；3D 场景自带缓慢推近，纯文字场景要让卡片动起来，或缩短 `min` |
| 没有音轨 | 配音全部缺失 | 先跑 `tts.py` |

联系表 `out/<id>.sheet.jpg` 每格是场景正中的一帧，渲完先看这张。

静止检测用的是 ffmpeg 的 `freezedetect`，噪声容差固定 0.001（默认值）。调高到 0.003 会把缓慢推近误判成静止；检测器对「一直静止到片尾」的段落不输出结束时间，`check.py` 已按片尾补算，改脚本时别丢掉这段逻辑。

## 新写的纯文字场景被判静止

没有 3D 的场景（`text`、`boundary`）出完入场动画后画面就定住了。`boundary` 的卡片已带缓慢浮动和放大；自己加的纯文字场景也要给容器一个随帧变化的 `transform`（缩放比位移有效），否则过不了静止检查。

## 角落标签被顶部的爻压住

卦象会缓慢推近，放到上限时最上面的爻会到画面 y≈100 的位置。标签默认在 `top: 118`、离左右边 104px。如果改了推近参数（`Scene3D.tsx` 里的 `0.95 * Math.min(…, 1.085)`）或把标签往里挪，先出第 4 场景正中一帧看一眼：爻的右端不应进入 x>930、左端不应进入 x<110 的区域。

## 渲染报 WebGL / three 相关错误，或 3D 画面全空

- 加 `--gl=angle` 或 `--gl=swangle` 重试：`npx remotion render ... --gl=angle`
- 确认 `three` 与 `@react-three/fiber`、`@remotion/three` 版本匹配模板 `package.json`（fiber 9 + three 0.18x + remotion 4.0.x + React 19）
- 首次渲染会下载 Chrome Headless Shell（约 130 MB），需要网络

## 渲染闪烁 / 3D 动画不连贯

检查是否有组件用了 `useFrame` 或自增的 ref，必须改为 `useCurrentFrame()`。`<ThreeCanvas>` 内的 `<Sequence>` 必须带 `layout="none"`。

## 金色发灰发橄榄

`gl` 里漏了 `toneMapping: THREE.NoToneMapping`；或 `onCreated` 没把 clear color 设为透明。

## 文字显示为方框 / 字体不对

分两种情况：

- **画面里的片名、卦名不是小篆，变回了楷体**：这台机器没装崇羲篆体。安装包在 `E:\dsh\易经\字体\chongxi_seal\chongxi_seal.otf`，右键「为当前用户安装」即可；字体族名应为 `Chong Xi Small Seal`。
- **本机缺楷体或 Noto Serif SC**：`ls C:\Windows\Fonts | grep -i kai` 检查；装 Noto Serif SC 或改 `src/theme.ts` 的 `FONT_TITLE`。
- **读刻本语料（Kanseki）时异体字显示成方框**（如 𧰼、𤣥、𩔖）：这些字在扩展 B 区，系统字体没有。装 `HanaMinA.ttf` 和 `HanaMinB.ttf`（两个都要，在 `E:\dsh\易经\字体\hanazono-20170904\`），系统会自动用它们补字，不用改任何设置。

## 换了一台机器渲染，画面和原来不一样

渲染机需要三样字体：楷体（Windows 自带）、崇羲篆体、Noto Serif SC。缺崇羲篆体只是片名没有小篆；缺楷体会回退到 Noto Serif SC，字形风格会变。渲染前在工程目录跑一次 `npx remotion still Episode out/f.png --frame=130 --props=src/data/episodes/ep001.json`，看片名是不是小篆。

## 字幕压到了注释文字

字幕位置在 `src/ui/Caption.tsx` 的 `top`（默认 1726）。如果某个场景的 `note` 很长、折了行，把该场景的 note 写短，或把字幕再下移。

## 渲染慢

40 秒竖屏 1080×1920 在 i5-9400F 上约 2.3 分钟。可加 `--concurrency=8`；先用 `npx remotion still` 抽帧检查，不要反复整片渲染。

## 同步脚手架后，我写的分镜 / 配音 / 成片不见了

`scaffold.ps1` 同步代码时不动 `content/`、`public/audio/`、`out/`、`src/data/episodes/`。如果这些被覆盖了，说明用的是 v1.1 之前的脚手架，重新跑一次 `tts.py` 即可恢复分镜和配音（成片需重渲）。

## Remotion 许可

个人及 ≤ 3 人团队免费；公司使用需购买 Remotion Company License。
