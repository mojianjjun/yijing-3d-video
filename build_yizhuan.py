"""
从资料库的《周易》经传全文（殆知阁）解析出易传，写成 template/src/data/yizhuan.ts，
并用 Kanseki 繁体刻本（KR1a0001）逐句核对。

殆知阁文本的排版规律（2026-12-28 实测）：
  - 64 卦各一块，标题「NN. 卦名（卦X）」（屯卦用全角句点「03．」）
  - 普通卦：卦辞 → 《彖》曰 → 《象》曰（大象）→ 每爻一行、后跟《象》曰（小象）
  - 乾、坤：先列全部爻辞（含用九、用六）→ 《彖》曰 → 《象》曰（大象 + 全部小象合写）→ 《文言》
  - 折行的续行也带全角缩进，所以不能按缩进判断段落；
    这里用「以结构标记开头才算新行」的规则合并续行
  - 系辞上的标题拆成「系辞」「上」两行，「上」与首段正文同行

用法：
  python build_yizhuan.py [--lib 资料库目录] [--out 输出 ts] [--report 核对报告]
"""
import argparse, json, os, re, subprocess, sys

def load_opencc():
    try:
        import opencc
    except ImportError:
        subprocess.run([sys.executable, '-m', 'pip', 'install', '-q', 'opencc-python-reimplemented'], check=True)
        import opencc
    return opencc

HERE = os.path.dirname(os.path.abspath(__file__))
ap = argparse.ArgumentParser()
ap.add_argument('--lib', default=r'E:\dsh\易经\资料库')
ap.add_argument('--out', default=os.path.join(HERE, '..', 'template', 'src', 'data', 'yizhuan.ts'))
ap.add_argument('--report', default=os.path.join(HERE, '..', 'data', 'yizhuan-report.json'))
args = ap.parse_args()
SRC = os.path.join(args.lib, '公版注疏', '殆知阁', '周易.txt')
KR = os.path.join(args.lib, '公版注疏', 'Kanseki', 'KR1a0001.txt')

cc = load_opencc()
s2t, t2s = cc.OpenCC('s2t').convert, cc.OpenCC('t2s').convert

# 殆知阁繁转简时产生的错字（刻本与通行本一致，仅此本错）。解析前修正；版本异文不在此列，见 data/yizhuan-variants.md
SRC_TYPOS = [
    ('栋挠', '栋桡'),           # 大过：卦辞、彖传用「橈」，与 hexagrams.ts 一致
    ('万国威宁', '万国咸宁'),   # 乾彖
    ('已日乃孚', '巳日乃孚'),   # 革卦辞、彖
    ('牵覆在中', '牵复在中'),   # 小畜九二小象
    ('嗃々', '嗃嗃'),           # 家人九三小象（々为重文符）
    ('天地絪温', '天地絪縕'),     # 系辞下（原文「絪」已是繁体，只错了后一个字）
    # —— 2026-12-28 逐字核对异文表后确认的殆知阁错字（刻本与通行本一致，仅此本错）——
    ('宜寻建侯', '宜建侯'),       # 屯彖：衍「寻」
    ('因而不失其所', '困而不失其所'),   # 困彖
    ('出附于地', '山附于地'),     # 剥大象
    ('盱豫不悔', '盱豫有悔'),     # 豫六三小象
    ('后入天地', '后入于地'),     # 明夷上六小象
    ('善补过者也', '善补过也'),   # 系辞上
    ('杵臼之利', '臼杵之利'),     # 系辞下
    ('履校灭趾', '屦校灭趾'),     # 系辞下引噬嗑初九（噬嗑本卦的爻辞不误）
    ('躁万物者莫乎火', '燥万物者莫熯乎火'),   # 说卦
    ('离谓之中男。', ''),         # 说卦：重复录入的一句（其后紧接「离再索而得女，故谓之中女」）
]
def fix_src(s):
    for a, b in SRC_TYPOS: s = s.replace(a, b)
    return s

def to_trad(s):
    """简转繁，并统一到 hexagrams.ts 的既有体例：「无咎」「无攸」用「无」，「于」不用「於」，「凶」不用「兇」；卦名「無妄」保留。"""
    s = s2t(s).replace('無妄', '\x00').replace('無', '无').replace('於', 'on'.replace('on', '于')).replace('兇', '凶').replace('爲', '為').replace('牽覆', '牽復').replace('反覆', '反復')
    return s.replace('\x00', '無妄')

# ---------- 读入并按结构标记合并续行 ----------
raw = fix_src(open(SRC, encoding='utf-8').read())
body = raw[raw.find('01.'):]
if not body.startswith('　　'):
    body = '　　' + body
HEAD = re.compile(r'^(\d{2})[.．]\s*(\S+?)（卦')
PART_HEAD = {'系辞', '系辞下', '说卦', '序卦', '杂卦'}
NEW = re.compile(r'^(《[^》]{1,4}》：|《彖》曰|《象》曰|《文言》曰|《易》曰|(初[九六]|[九六][二三四五]|上[九六]|用[九六])[，：]|(初[九六]|[九六][二三四五]|上[九六])曰)')
lines = []
for ln in body.split('\n'):
    s = ln.strip()
    if not s or re.fullmatch(r'[ⅰⅱⅲⅳⅴⅵⅶⅶⅷⅸⅸⅹⅺⅻ]+', s) or re.match(r'^[（(].*[上下][）)]$', s):
        continue
    if s.startswith('上') and lines and lines[-1] == '系辞':
        s = s[1:]                                   # 「上天尊地卑」→ 去掉标题残留的「上」
        lines.append(s); continue
    if HEAD.match(s) or s in PART_HEAD or NEW.match(s) or lines[-1] in PART_HEAD or HEAD.match(lines[-1]):
        lines.append(s)                          # 结构标记开头，或上一行是标题 → 另起一行
    elif lines:
        lines[-1] += s
# 有的卦把《彖》曰接在卦辞同一行（如蒙卦），有的小象写作不带书名号的「象曰」（如归妹九四）：
# 把行内的结构标记切到行首，并统一写成《象》曰 / 《彖》曰
_MARK = re.compile(r'(?=(?:《)?(?:彖|象)(?:》)?曰[：“]|《文言》曰)')
def _norm(p):
    p = re.sub(r'^《?彖》?曰', '《彖》曰', p)
    return re.sub(r'^《?象》?曰', '《象》曰', p)
lines = [_norm(p) for l in lines for p in _MARK.split(l) if p]
heads = [(i, int(HEAD.match(l).group(1)), HEAD.match(l).group(2)) for i, l in enumerate(lines) if HEAD.match(l)]   # 切分之后再定位
assert len(heads) == 64, f'应识别 64 卦，实际 {len(heads)}'
def idx_exact(title):
    for i, l in enumerate(lines):
        if l == title: return i
    raise KeyError(title)
I_XICI = idx_exact('系辞'); I_XIA = idx_exact('系辞下'); I_SHUO = idx_exact('说卦'); I_XU = idx_exact('序卦'); I_ZA = idx_exact('杂卦')

POS = ['初', '二', '三', '四', '五', '上']
YAO = re.compile(r'^(初[九六]|[九六][二三四五]|上[九六]|用[九六])[，：]')
def yao_index(name):
    if name.startswith('用'): return 0
    p = name[0] if name[0] in '初上' else name[1]
    return POS.index(p) + 1
def after_colon(l):
    return l[l.find('：') + 1:] if '：' in l[:8] else l[4:]

names, guaci, tuan, daxiang, xiaoxiang, wenyan = {}, {}, {}, {}, {}, {}
for k, (start, num, name) in enumerate(heads):
    end = heads[k + 1][0] if k + 1 < 64 else I_XICI
    blk = lines[start + 1:end]
    names[num] = name
    order, para = [], []
    i = 0
    while i < len(blk):
        l = blk[i]
        if l.startswith('《文言》曰'):
            wenyan[num] = [after_colon(l)] + blk[i + 1:]        # 之后每行都已按「X曰」「《易》曰」等标记起段
            break
        if l.startswith('《彖》曰'):
            tuan[num] = after_colon(l)
        elif l.startswith('《象》曰'):
            txt = after_colon(l)
            if num == 1:                                   # 只有乾卦是大象 + 七条小象合写
                daxiang[num] = txt[:txt.find('“')].rstrip('。')
                exps = re.findall(r'“[^”]+”，([^。]+)。', txt)
                assert len(exps) == 7, f'卦 {num} 小象应为 7 条，实际 {len(exps)}'
                xiaoxiang[num] = dict(zip([1, 2, 3, 4, 5, 6, 0], [e.strip() for e in exps]))
            elif not order:
                daxiang[num] = txt
            else:
                xiaoxiang.setdefault(num, {})[order[-1]] = txt
        elif YAO.match(l):
            m = YAO.match(l); yi = yao_index(m.group(1)); order.append(yi)
            if num in (1, 2) or num not in guaci:      # 乾坤：爻辞单独成行
                pass
        elif l.startswith('《') and num not in guaci:
            guaci[num] = l.split('》：', 1)[1] if '》：' in l[:6] else l     # 去掉「《乾》：」前缀，只存正文
        i += 1
    assert num in tuan and num in daxiang, f'卦 {num} 缺彖传或大象'
    want = 7 if num in (1, 2) else 6                          # 乾坤多一条：用九 / 用六
    assert len(xiaoxiang.get(num, {})) == want, f'卦 {num} 小象 {len(xiaoxiang.get(num, {}))} 条，应 {want}；爻序 {order}，小象键 {sorted(xiaoxiang.get(num, {}))}'

def sentences(parts):
    """合成全文，并按句号切句（保留句末标点）。"""
    text = ''.join(parts)
    ss = [s + '。' for s in text.split('。') if s.strip()]
    return text, ss
XICI = {'上': sentences(lines[I_XICI + 1:I_XIA]), '下': sentences(lines[I_XIA + 1:I_SHUO])}
SHUO = sentences(lines[I_SHUO + 1:I_XU]); XU = sentences(lines[I_XU + 1:I_ZA]); ZA = sentences(lines[I_ZA + 1:])

tt = to_trad
D = {'names': {n: tt(v) for n, v in names.items()}, 'guaci': {n: tt(v) for n, v in guaci.items()},
     'tuans': {n: tt(v) for n, v in tuan.items()}, 'daxiang': {n: tt(v) for n, v in daxiang.items()},
     'xiaoxiang': {n: {k: tt(v) for k, v in d.items()} for n, d in xiaoxiang.items()},
     'wenyan': {n: [tt(x) for x in ps] for n, ps in wenyan.items()},
     'xici': {p: (tt(t), [tt(x) for x in ss]) for p, (t, ss) in XICI.items()},
     'shuogua': (tt(SHUO[0]), [tt(x) for x in SHUO[1]]), 'xugua': (tt(XU[0]), [tt(x) for x in XU[1]]), 'zagua': (tt(ZA[0]), [tt(x) for x in ZA[1]])}

# ---------- 与 Kanseki 刻本逐句核对（小句 ≥4 字，去标点、转简体后比对） ----------
strip = lambda s: re.sub(r'[\s，。、；：「」『』“”"\'（）()？！?·《》/＿\-\[\]【】：:‘’]', '', s)
kr_raw = open(KR, encoding='utf-8').read()
kr = strip(t2s(kr_raw))
def clauses(s):
    return [c for c in re.split(r'[，。、；：？！“”‘’「」《》]', t2s(s)) if len(strip(c)) >= 4]
report, miss = {}, []
def check(unit, text):
    cs = clauses(text); h = sum(1 for c in cs if strip(c) in kr); report[unit] = [h, len(cs)]
    miss.extend((unit, c) for c in cs if strip(c) not in kr)
for n, s in D['tuans'].items(): check(f'彖{n:02d}', s)
for n, s in D['daxiang'].items(): check(f'大象{n:02d}', s)
for n, d in D['xiaoxiang'].items():
    for k, s in d.items(): check(f'小象{n:02d}-{k}', s)
for n, ps in D['wenyan'].items():
    for j, s in enumerate(ps, 1): check(f'文言{n:02d}-{j}', s)
for part, (_, ss) in D['xici'].items():
    for j, s in enumerate(ss, 1): check(f'系辞{part}-{j:02d}', s)
for nm, (_, ss) in (('说卦', D['shuogua']), ('序卦', D['xugua']), ('杂卦', D['zagua'])):
    for j, s in enumerate(ss, 1): check(f'{nm}-{j:02d}', s)
H = sum(h for h, _ in report.values()); T = sum(t for _, t in report.values())

# ---------- 卦辞与 hexagrams.ts（此前已双库核对）交叉比对 ----------
HEX_TS = os.path.join(os.path.dirname(args.out), 'hexagrams.ts')
hex_src = open(HEX_TS, encoding='utf-8').read()
hex_guaci = {int(m.group(1)): m.group(2).split('：', 1)[1] for m in re.finditer(r"num: (\d+),.*?guaci: '([^']*)'", hex_src)}   # 去掉「乾：」前缀
gc_mismatch = []
for n in range(1, 65):
    a = strip(t2s(tt(guaci[n]))); b = strip(t2s(hex_guaci[n]))
    if a != b: gc_mismatch.append((n, tt(guaci[n]), hex_guaci[n]))

# ---------- 写 TS ----------
q = lambda s: "'" + s.replace('\\', '\\\\').replace("'", "\\'") + "'"
o = ['// 易传（十翼）与卦辞：彖传、象传（大象、小象）、文言、系辞上下、说卦、序卦、杂卦。繁体，通行本用字。',
     '// 由 tools/build_yizhuan.py 从资料库《周易》全文（殆知阁）解析生成，并与 Kanseki 刻本逐句核对。不要手改，要改就改解析器。',
     f'// 核对：{H}/{T} 个小句（≥4 字）在刻本中逐字命中；未命中条目见 data/yizhuan-report.json（多为版本异文）。',
     '// 卦辞不在这里：以 hexagrams.ts 为唯一来源（本脚本会把两边的卦辞交叉比对，结果写进 data/yizhuan-variants.md）']
o += ['export const TUAN: Record<number, string> = {'] + [f'  {n}: {q(D["tuans"][n])},' for n in range(1, 65)]
o += ['};', 'export const DAXIANG: Record<number, string> = {'] + [f'  {n}: {q(D["daxiang"][n])},' for n in range(1, 65)]
o += ['};', '// 小象：按卦序取，再按爻序取（1–6）；乾、坤另有 0 = 用九 / 用六', 'export const XIAOXIANG: Record<number, Record<number, string>> = {']
for n in range(1, 65):
    o.append(f'  {n}: {{ ' + ', '.join(f'{k}: {q(v)}' for k, v in sorted(D['xiaoxiang'].get(n, {}).items())) + ' },')
o += ['};', '// 文言只释乾、坤两卦，按「X曰」「《易》曰」等起段', 'export const WENYAN: Record<number, string[]> = {']
for n in (1, 2): o.append(f'  {n}: [\n' + '\n'.join(f'    {q(x)},' for x in D['wenyan'].get(n, [])) + '\n  ],')
o += ['};', '// 长篇的传：全文 + 按句切分的句子表（刻本折行不可靠，不强行分段）', 'export type Part = { key: string; name: string; text: string; sentences: string[] };']
def part(key, name, text, ss, indent='    '):
    """Part 对象字面量：{ key, name, text, sentences }"""
    body = '\n'.join(f'{indent}{q(x)},' for x in ss)
    return f'{{ key: {q(key)}, name: {q(name)}, text: {q(text)}, sentences: [\n{body}\n{indent[:-2]}] }}'
def export(const, key, name, text, ss):
    return f'export const {const}: Part = ' + part(key, name, text, ss) + ';'
o.append('export const XICI: Part[] = [\n' + part('xici-上', '繫辭上', *D['xici']['上']) + ',\n' + part('xici-下', '繫辭下', *D['xici']['下']) + '\n];')
o.append(export('SHUOGUA', 'shuogua', '說卦', *D['shuogua']))
o.append(export('XUGUA', 'xugua', '序卦', *D['xugua']))
o.append(export('ZAGUA', 'zagua', '雜卦', *D['zagua']))
o += ['// 「传」的全部部分，按通行顺序。供全书目录与逐句讲解用', 'export const YIZHUAN_PARTS: Part[] = [...XICI, SHUOGUA, XUGUA, ZAGUA];']
os.makedirs(os.path.dirname(args.out), exist_ok=True)
open(args.out, 'w', encoding='utf-8').write('\n'.join(o) + '\n')
os.makedirs(os.path.dirname(args.report), exist_ok=True)
json.dump({'source': SRC, 'check': KR, 'hit': H, 'total': T, 'units': report, 'misses': [{'unit': u, 'clause': c} for u, c in miss]},
          open(args.report, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)

# 异文表：未命中的小句 + 刻本对应原文（按小句首尾各 2 字在刻本中定位）
kr_plain = re.sub(r'\s+', ' ', kr_raw)
def kr_context(clause):
    key = strip(t2s(clause))
    for m in re.finditer(re.escape(key[:2]), kr_plain):
        seg = kr_plain[m.start():m.start() + 120]
        if key[-2:] in seg: return seg[:100]
    return '（刻本中未定位，需人工核对）'
with open(os.path.join(os.path.dirname(args.report), 'yizhuan-variants.md'), 'w', encoding='utf-8') as f:
    f.write('# 易传异文表（自动生成，待人工审）\n\n')
    f.write('殆知阁本与 Kanseki 刻本不一致的小句。数据表取殆知阁（通行本）读法；审阅时判断是版本异文（保留）还是殆知阁错字（加进 build_yizhuan.py 的 SRC_TYPOS）。\n\n')
    f.write('| 单元 | 数据表（殆知阁） | 刻本原文 | 判断 |\n|---|---|---|---|\n')
    for u, c in miss: f.write(f'| {u} | {c} | {kr_context(c)} | |\n')
    if gc_mismatch:
        f.write('\n## 卦辞：殆知阁本 与 hexagrams.ts 不一致\n\n| 卦 | 殆知阁（转繁） | hexagrams.ts |\n|---|---|---|\n')
        for n, a, b in gc_mismatch: f.write(f'| {n} | {a} | {b} |\n')

print(f'卦辞 {len(guaci)}  彖传 {len(tuan)}  大象 {len(daxiang)}  小象 {sum(len(d) for d in xiaoxiang.values())}（应 386：384 爻 + 用九、用六）')
print(f'文言 乾 {len(D["wenyan"].get(1, []))} 段 / 坤 {len(D["wenyan"].get(2, []))} 段；系辞上 {len(D["xici"]["上"][1])} 句、下 {len(D["xici"]["下"][1])} 句；说卦 {len(D["shuogua"][1])} / 序卦 {len(D["xugua"][1])} / 杂卦 {len(D["zagua"][1])} 句')
print(f'传的总字数（繁体）：' + '、'.join(f'{k} {len(v[0])}' for k, v in D['xici'].items()) + f'；说卦 {len(D["shuogua"][0])}；序卦 {len(D["xugua"][0])}；杂卦 {len(D["zagua"][0])}')
print(f'刻本核对：{H}/{T} 小句命中（{H / T * 100:.1f}%），未命中 {len(miss)}')
print(f'卦辞与 hexagrams.ts 交叉比对：{64 - len(gc_mismatch)}/64 一致')
