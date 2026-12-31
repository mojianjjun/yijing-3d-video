"""
渲染前校验：拦住写错的集 JSON 和被改坏的数据表。只读，不改任何文件。

用法（在项目根目录）：
  python scripts/validate.py content/ep001.json      校验一集
  python scripts/validate.py --data                  校验六十四卦数据表自身

退出码：0 = 无 ERROR（可以有 WARN）；2 = 有 ERROR。
tts.py 每次配音前会自动调用这里的 check_episode。

检查项（E = ERROR，W = WARN）：
  E  id 与文件名一致；场景类型合法；卦、爻能找到；爻变前后不是同一卦
  E  口播 ≤ 40 字，不含阿拉伯数字、字母，不含合规红线词
  E  屏显标题、副题、注释用繁体，不含阿拉伯数字、字母
  E  屏显引文出自某一卦时，背景卦必须是那一卦
  W  口播 > 30 字；标题过长；引文在多卦重复出现；pronounce 里的字没出现
"""
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
HEX_TS = os.path.join(HERE, "..", "src", "data", "hexagrams.ts")

SCENE_TYPES = {"wheel", "hexagram", "morph", "quote", "text", "hook", "principle", "boundary", "outro", "trigrams", "ruler", "relations", "cuozong", "commentary", "story"}
YAO_TYPES = {"hexagram", "quote", "hook", "principle", "outro", "ruler", "relations", "commentary", "story"}  # 可以写 yao 的场景
HEX_TYPES = {"hexagram", "principle", "outro", "trigrams", "ruler", "relations", "cuozong"}  # 必须写 hexagram 的场景
PACES = {"classic", "douyin"}
NATURE = {"111": "天", "110": "澤", "101": "火", "100": "雷", "011": "風", "010": "水", "001": "山", "000": "地"}
# 只在简体里出现的常用字（不含「于、无、云、后、里」这类繁简同形的字）。
# 屏显标题、副题、注释里出现它们，说明混入了简体。
# 只在简体里出现的常用字，逐字确认过繁体另有写法。
# 屏显标题、副题、注释里出现它们，说明混入了简体。
# 注意不要把繁简同形的字放进来（如 落、探、念、暗、排、播、凌），否则会误报。
SIMPLIFIED_ONLY = set(
    "经龙潜见风发则为说与观复疗尽岁双权劝层岂赚钱识买实爱卫护让谢调谈谋谐谨废径众优会伞伟传伤体余侧俩俭债"
    "儿党兰关兴养内册写军农冯冲决况冻净凉减几凭凯击凿划刘刚创删别剂剑动励劳势区华协单卖厅历厉压厌县参变"
    "号叹吗员响哑浑浓润渐汉汤沟没泪洁浅测济悬惧惊愤愿损换检摆撑敌数断旧时显机杀杂条来杨极构标栏桥档楼欢"
    "欧残毕气汇诚现确读书写词译议记讲许论设访证画畅纲纪纬纯练编缘续缺职联肠肤肾肿脉脏脑药补营贝负贞贡财"
    "责贤败账货质贩贪贫购贯贱贴贸费贺赈赋赖赞赠趋践车转轮软轻载较辅辈输辞辩边达迁过迈运还这进远违连迟适"
    "选递遗邮邻郑酿释钟钢钱铁铃铜银锁错锦键镇门闪闭问闯闲间闷闹闻队阳阴阵阶际陆陈险随隐难雾韦韩页顶项顺"
    "须顾顿颁颂预领颇频颗题颜额飘飞饭饮饰饱驱驶驾验骑骗鱼鲁鲜鸟凤鸣鸦鹅鹤麦黄齐齿龟仅应业"
)

# 平台合规：这些词出现在口播里直接报错
BANNED = ["算命", "占卜", "改运", "转运", "化解", "消灾", "开光", "求签", "看相", "风水布局", "彩票"]
# 这些字的读法取决于上下文或很生僻，口播用到时提醒作者成片后听一遍。
# 读法固定的（爻、姤、夬、遯、睽、蹇、噬嗑、彖等）已内置在 tts.py，不在这里重复提醒。
from pronounce_data import MULTI_READING, spoken_text   # 与配音脚本共用同一张读音表


# ---------- 数据表 ----------
def load_hexagrams() -> list[dict]:
    src = open(HEX_TS, encoding="utf-8").read()
    row = re.compile(
        r"\{ num: (\d+), name: '([^']+)', simplified: '([^']+)', title: '([^']+)', lines: \[([^\]]+)\], "
        r"guaci: '([^']*)'(?:, yao: \[([^\]]*)\])?(?:, extra: \{ name: '([^']+)', text: '([^']+)' \})? \}")
    out = []
    for m in row.finditer(src):
        yao = re.findall(r"'([^']*)'", m.group(7)) if m.group(7) else []
        out.append({
            "num": int(m.group(1)), "name": m.group(2), "simplified": m.group(3), "title": m.group(4),
            "lines": "".join(c.strip() for c in m.group(5).split(",")), "guaci": m.group(6), "yao": yao,
            "extra": {"name": m.group(8), "text": m.group(9)} if m.group(8) else None,
        })
    return out


def resolve(table: list[dict], ref) -> dict | None:
    if isinstance(ref, int):
        return table[ref - 1] if 1 <= ref <= 64 else None
    key = str(ref).removesuffix("卦")
    for h in table:
        if key in (h["name"], h["simplified"], h["title"]) or h["title"].endswith(key):
            return h
    return None


def yao_name(h: dict, index: int) -> str:
    pos = ["初", "二", "三", "四", "五", "上"][index - 1]
    yang = h["lines"][index - 1] == "1"
    return f"{pos}{'九' if yang else '六'}" if pos in ("初", "上") else f"{'九' if yang else '六'}{pos}"


def norm(s: str) -> str:
    return re.sub(r"[\s，。、；;：:·「」『』“”\"'（）()！!？?《》]", "", s or "")


def check_data() -> tuple[list[str], list[str]]:
    errors, warns = [], []
    table = load_hexagrams()
    if len(table) != 64:
        errors.append(f"数据表：解析到 {len(table)} 卦，应为 64")
        return errors, warns
    for i, h in enumerate(table, start=1):
        if h["num"] != i:
            errors.append(f"数据表：第 {i} 条的卦序是 {h['num']}")
        if len(h["lines"]) != 6 or set(h["lines"]) - {"0", "1"}:
            errors.append(f"数据表：第 {h['num']} 卦 {h['name']} 的爻不是 6 个 0/1：{h['lines']}")
            continue
        # 八纯卦写作「乾為天」，其余写作「上卦之象 + 下卦之象 + 卦名」
        if h["lines"][:3] != h["lines"][3:]:
            expect = NATURE[h["lines"][3:]] + NATURE[h["lines"][:3]] + h["name"]
            if h["title"] != expect:
                errors.append(f"数据表：第 {h['num']} 卦卦名「{h['title']}」与爻不符，应为「{expect}」")
        if not h["guaci"].startswith((h["name"], h["simplified"])):
            errors.append(f"数据表：第 {h['num']} 卦卦辞开头与卦名不符：{h['guaci'][:6]}")
        if len(h["yao"]) != 6:
            errors.append(f"数据表：第 {h['num']} 卦 {h['name']} 的爻辞不是 6 条（{len(h['yao'])}）")
        else:
            for k, t in enumerate(h["yao"], start=1):
                if not t or not t.endswith("。"):
                    warns.append(f"数据表：第 {h['num']} 卦 {yao_name(h, k)} 的爻辞格式异常：{t!r}")
                if set(t) & SIMPLIFIED_ONLY and not set("无于") & set(t):
                    bad = sorted(set(t) & SIMPLIFIED_ONLY)
                    warns.append(f"数据表：第 {h['num']} 卦 {yao_name(h, k)} 爻辞含疑似简体字 {''.join(bad)}：{t}")
        if (h["num"] in (1, 2)) != bool(h["extra"]):
            errors.append(f"数据表：只有乾、坤应有「用九 / 用六」，第 {h['num']} 卦的 extra={h['extra']}")
    return errors, warns


# ---------- 一集 ----------
def texts_of(overlay: dict) -> list[tuple[str, str]]:
    return [(k, overlay[k]) for k in ("title", "subtitle", "note", "kicker", "tag", "nextLabel", "nextText") if isinstance(overlay.get(k), str) and overlay[k]]


def check_episode(ep: dict, filename: str = "") -> tuple[list[str], list[str]]:
    errors, warns = [], []
    table = load_hexagrams()
    if len(table) != 64:
        return [f"数据表损坏：只解析到 {len(table)} 卦"], []

    def where(i: int, msg: str) -> str:
        return f"第 {i} 场景：{msg}"

    m = re.fullmatch(r"(ep\d{3,4})\.json", filename or "")
    if m and ep.get("id") != m.group(1):
        errors.append(f"id「{ep.get('id')}」与文件名「{filename}」不一致")
    if not re.fullmatch(r"[A-Za-z0-9_-]{2,32}", str(ep.get("id", ""))):
        errors.append(f"id「{ep.get('id')}」不合法（只允许字母、数字、下划线、连字符）")

    scenes = ep.get("scenes") or []
    if not 3 <= len(scenes) <= 8:
        LONG = {"overview": 16, "long": 60}      # 导览可到 16 场，精讲（kind=long）可到 60 场
    if len(scenes) > LONG.get(ep.get("kind"), 8): warns.append(f"场景数 {len(scenes)}，建议 3–8 个（导览可到 16、精讲可到 60）")
    pace = ep.get("pace", "classic")
    if pace not in PACES:
        errors.append(f"未知 pace「{pace}」，可选 classic / douyin")

    ep_pron = ep.get("pronounce") or {}
    if not isinstance(ep_pron, dict):
        errors.append("pronounce 应是 {原字: 替身} 形式的对象")
        ep_pron = {}
    all_voice = " ".join((s.get("voice") or "") for s in scenes)
    for src in ep_pron:
        if src not in all_voice:
            warns.append(f"pronounce 里的「{src}」在本集口播中没有出现")

    total = 0.0
    for i, s in enumerate(scenes, start=1):
        t = s.get("type")
        if t not in SCENE_TYPES:
            errors.append(where(i, f"未知场景类型「{t}」"))
            continue
        total += float(s.get("min", 3.0))

        # —— 卦与爻 ——
        hexa = None
        if "hexagram" in s:
            hexa = resolve(table, s["hexagram"])
            if not hexa:
                errors.append(where(i, f"找不到卦「{s['hexagram']}」"))
        if t in HEX_TYPES and "hexagram" not in s:
            errors.append(where(i, f"{t} 场景必须写 hexagram"))
        if t == "morph":
            a, b = resolve(table, s.get("from")), resolve(table, s.get("to"))
            if not a or not b:
                errors.append(where(i, f"找不到卦「{s.get('from')}」或「{s.get('to')}」"))
            elif a is b:
                errors.append(where(i, f"爻变前后是同一卦「{a['name']}」，没有可变的爻"))
        y = s.get("yao")
        if y is not None:
            if t not in YAO_TYPES or hexa is None:
                errors.append(where(i, f"yao 只能用在带 hexagram 的 {' / '.join(sorted(YAO_TYPES))} 场景"))
            elif not isinstance(y, int) or isinstance(y, bool) or not 0 <= y <= 6:
                errors.append(where(i, f"yao 应为 0–6 的整数，现在是 {y!r}"))
            elif y == 0 and not hexa["extra"]:
                errors.append(where(i, f"{hexa['name']} 没有「用九 / 用六」，yao 不能为 0"))
        if t == "outro" and (y is None or y == 0):
            errors.append(where(i, "outro 场景必须用 yao 指明当前是哪一爻（1–6），才能预告下一爻"))
        if t == "commentary":
            items = s.get("items")
            if not isinstance(items, list) or not items:
                errors.append(where(i, "commentary 场景要写 items，每项 {name, text}"))
            else:
                for it in items:
                    if not isinstance(it, dict) or not it.get("name") or not it.get("text"):
                        errors.append(where(i, "commentary 的每一项都要有 name 和 text"))
                    elif len(it["text"]) > 24:
                        warns.append(where(i, f"注疏「{it.get('name')}」{len(it['text'])} 字，超过 24 字会折行，建议压短"))
        if t == "story" and not s.get("person"):
            errors.append(where(i, "story 场景要写 person（人物）"))
        if t == "story" and s.get("person"):
            sp = [c for c in s["person"] if c in SIMPLIFIED_ONLY]
            if sp:
                errors.append(where(i, f"人物名「{s['person']}」含简体字 {''.join(sp)}，屏显应用繁体"))
        if t == "story" and not (s.get("overlay") or {}).get("note"):
            warns.append(where(i, "story 场景建议把故事写在 overlay.note"))
        if t == "hook" and i != 1:
            warns.append(where(i, "hook 是开场断言，建议放在第 1 个场景"))
        if t == "boundary" and not (s.get("overlay") or {}).get("title"):
            warns.append(where(i, "boundary 场景建议写 overlay.title，说明什么情况下不适用"))

        # —— 口播 ——
        voice = s.get("voice") or ""
        if voice:
            if len(voice) > 40:
                errors.append(where(i, f"口播 {len(voice)} 字，超过 40 字上限"))
            elif len(voice) > 30:
                warns.append(where(i, f"口播 {len(voice)} 字，建议不超过 {40 if ep.get('kind') == 'long' else 30} 字")) if len(voice) > (40 if ep.get('kind') == 'long' else 30) else None
            hit = re.search(r"[0-9A-Za-z]+", voice)
            if hit:
                errors.append(where(i, f"口播含阿拉伯数字或字母「{hit.group()}」，改写成汉字"))
            for w in BANNED:
                if w in voice:
                    errors.append(where(i, f"口播含合规红线词「{w}」"))
            pr = {**ep_pron, **(s.get("pronounce") or {})}
            # 场景时长比口播长太多，成片会出现大段无声（抖音观众会划走）。口播时长按每秒 6 字估
            cps = 5.0 if ep.get('pace', 'classic') == 'classic' else 6.0          # 抖音节奏语速 +10%，短句更快
            max_dead = 5.5 if ep.get('pace', 'classic') == 'classic' else 3.0     # 慢节奏长视频给画面留时间，抖音不行
            est = len(re.sub(r'[^\u4e00-\u9fffA-Za-z0-9]', '', voice)) / cps + 0.3
            # 阈值随节奏：抖音 3 秒（与成片检查对齐），慢节奏 5.5 秒
            if s.get('min', 3) > est + max_dead:
                warns.append(where(i, f"场景时长 {s.get('min')} 秒，口播约 {est:.1f} 秒，成片会有约 {s.get('min') - est:.1f} 秒无声；把该场的 min 改到口播时长加 1 秒左右"))
            # 先按配音同样的方式替换，再在「实际送进引擎的文本」里找多音字；表里已覆盖的不会误报
            risky = sorted({ch for ch in spoken_text(voice, pr) if ch in MULTI_READING})
            if risky:
                warns.append(where(i, f"口播含多音或生僻字 {''.join(risky)}，读音表没有覆盖这个字，确认读法后写进 pronounce"))
            for src in (s.get("pronounce") or {}):
                if src not in voice:
                    warns.append(where(i, f"pronounce 里的「{src}」在本句口播中没有出现"))
        else:
            if s.get("pronounce"):
                warns.append(where(i, "场景没有口播，pronounce 不会生效"))
            if s.get("voiceName"):
                warns.append(where(i, "场景没有口播，voiceName 不会生效"))
            if s.get("basis"):
                warns.append(where(i, "写了 basis 但没有口播"))

        # —— 屏显文字 ——
        overlay = s.get("overlay") or {}
        for key, val in texts_of(overlay):
            bad = sorted(set(val) & SIMPLIFIED_ONLY) if key != "kicker" else []
            if bad:
                errors.append(where(i, f"屏显 {key}「{val}」含简体字 {''.join(bad)}，屏显应用繁体"))
            hit = re.search(r"[0-9A-Za-z]+", val) if key in ("title", "subtitle", "note") else None
            if hit:
                errors.append(where(i, f"屏显 {key}「{val}」含阿拉伯数字或字母「{hit.group()}」"))
            if key == "title" and len(val) > 12:
                warns.append(where(i, f"title「{val}」{len(val)} 字，默认 210px 字号会超宽，请设 titleSize"))
            if key == "title" and "yao" in s and overlay.get("note") and len(overlay["note"]) < 4:
                warns.append(where(i, "note 太短，爻辞会显示不完整"))

        # —— 引文出处与背景卦一致 ——
        if hexa is not None:
            for key, val in texts_of(overlay):
                if key not in ("title", "subtitle") or len(norm(val)) < 4:  # 4 字是最常见的引文长度
                    continue
                nv = norm(val)
                hits = [
                    h["name"] for h in table
                    if nv in norm(h["guaci"])
                    or any(nv in norm(x) for x in h["yao"])
                    or (h["extra"] and nv in norm(h["extra"]["text"]))
                ]
                if hits and hexa["name"] not in hits and y is None:
                    errors.append(where(i, f"{key}「{val}」出自 {'、'.join(hits)}，但背景卦配的是 {hexa['name']}，不一致"))
                if len(hits) > 1 and y is None:
                    warns.append(where(i, f"{key}「{val}」在 {'、'.join(hits)} 中都出现，建议用 yao 指明是哪一爻"))

    if 0 < total < 20 or total > 120:
        if ep.get('kind') not in ('long', 'overview'):
            warns.append(f"各场景最短时长合计 {total:.0f} 秒，建议全片 30–90 秒")
    # 全书感：抖音剧本每场带 step（卦内第几步，如「第三步 · 惕」），收尾带 callback（接上一爻哪句话）
    if ep.get("pace", "classic") == "douyin":
        if not any(isinstance(sc.get("step"), str) and sc.get("step") for sc in ep.get("scenes", [])):
            warns.append('没有任何场景写 step（卦内第几步，来自 season/plan/<卦>.json 的 steps）')
    for i, sc in enumerate(ep.get("scenes", []), 1):
        if "step" in sc and not isinstance(sc["step"], str): warns.append(f'第{i}场 step 应是字符串')
        if "callback" in sc and not isinstance(sc["callback"], str): warns.append(f'第{i}场 callback 应是字符串')
    # 结构型：抖音剧本顶层必须写明，三选一；全季校验另查连续三集不得同型、分歧型不得过半
    if ep.get("pace", "classic") == "douyin" and ep.get("structure") not in ("misread", "debate", "failure"):
        warns.append('顶层缺 structure 或值不合法：misread 反误读 / debate 分歧 / failure 反例，三选一')
    # 不干瘪：具体度检查（只查能量化的两条；引语、处境靠写手和模板）
    voices = [sc.get("voice", "") for sc in ep.get("scenes", []) if sc.get("voice")]
    joined = "".join(voices)
    concrete = re.search(r"[一二三四五六七八九十百千万两]+[岁年月日里个人家天步石斤亩]|亭长|丞相|将军|大夫|太守|刺史|尚书|沛县|咸阳|洛阳|长安|临淄|邯郸|大梁", joined)
    if voices and not concrete:
        warns.append("全片口播没有任何具体名词（年龄、地点、数字、官职），会显得干瘪；补一个卡片里有出处的细节")
    formula = re.findall(r"不是[^，。！？]{1,10}[，,]\s*(而是|是)", joined)
    if len(formula) > 1:
        warns.append(f"金句公式「不是…是…」出现 {len(formula)} 次，全片最多一次")
    scenes_ = ep.get("scenes") or [{{}}]
    last = scenes_[-1].get("voice", "")
    if re.search(r"不是[^，。！？]{1,10}[，,]\s*(而是|是)", last):
        warns.append("收尾用了「不是…是…」格言体；改成观众今天能做的一个动作")

    return errors, warns


def main() -> int:
    if len(sys.argv) >= 2 and sys.argv[1] == "--data":
        errors, warns = check_data()
        for w in warns:
            print(f"WARN  {w}")
        for e in errors:
            print(f"ERROR {e}")
        print(f"数据表：{len(load_hexagrams())} 卦，{len(errors)} ERROR，{len(warns)} WARN")
        return 2 if errors else 0
    if len(sys.argv) < 2:
        print(__doc__)
        return 1
    with open(sys.argv[1], encoding="utf-8") as f:
        ep = json.load(f)
    errors, warns = check_episode(ep, os.path.basename(sys.argv[1]))
    for w in warns:
        print(f"WARN  {w}")
    for e in errors:
        print(f"ERROR {e}")
    print(f"{os.path.basename(sys.argv[1])}：{len(errors)} ERROR，{len(warns)} WARN")
    return 2 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
