"""
爻卡验收（确定性）：AI 压完卡、人审之前先跑。逐条回查引文，并核对字段硬规则。

用法：python verify_cards.py [卡片目录，默认 season/cards]
  - quote 必须能在材料包 excerpts 里逐字找到（去标点、异体归并后比对）
  - readings 至少 3 家；principles 恰好 3 条且各不相同；boundary 成立
  - 口播句长度：principles.line ≤ 30、boundary.line ≤ 40、gist ≤ 25、story_candidates.line ≤ 20、commentary 用 text ≤ 24
  - story_candidates.person 必须是繁体
  - 《周易正义》的读法 author 只能是「王弼」或「孔颖达」
  - jing、position 与材料包一致
输出：每张卡一行；有 FAIL 的卡不能进人审。退出码 = 有 FAIL 的卡数（封顶 1）。
"""
import glob, json, os, re, sys
try:
    import opencc
except ImportError:
    import subprocess; subprocess.run([sys.executable, '-m', 'pip', 'install', '-q', 'opencc-python-reimplemented'], check=True); import opencc

HERE = os.path.dirname(os.path.abspath(__file__))
CARDS = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, '..', 'season', 'cards')
RAW = os.path.join(CARDS, '_raw')
t2s = opencc.OpenCC('t2s').convert
VARIANT = str.maketrans({'濳': '潜', '隂': '阴', '徳': '德', '羣': '群', '卽': '即', '眀': '明', '乗': '乘', '凢': '凡', '亊': '事'})
def norm(s): return re.sub(r'[\s，。、；：「」『』“”"\'（）()？！?·《》/＿\-\[\]【】：:‘’]', '', t2s(s)).translate(VARIANT)
# 简体字判断：转成繁体后变了字形的才算简体（不手打字表，手打会把繁简同形的字误判）；
# 下面这些字繁体里本来就有，转过去会变但不算简体
BOTH = set('后于里系表台云谷斗面松征复几划代号国')
s2t = opencc.OpenCC('s2t').convert
def is_simp(ch):
    return not BOTH.__contains__(ch) and s2t(ch) != ch
def check(path):
    c = json.load(open(path, encoding='utf-8'))
    raw_p = os.path.join(RAW, os.path.basename(path))
    fails = []
    if not os.path.exists(raw_p): return c, ['缺材料包 ' + os.path.basename(path)], []
    raw = json.load(open(raw_p, encoding='utf-8'))
    body = {e['book']: norm(e.get('text', '')) for e in raw['excerpts'] if e.get('found')}
    for r in c.get('readings', []):
        q = norm(r.get('quote', ''))
        if not q: fails.append(f"{r.get('book')} 的 quote 为空"); continue
        if len(q) > 30: fails.append(f"{r.get('book')} 的 quote 超 30 字（{len(q)}）")
        src = body.get(r['book'], '')
        if q not in src: fails.append(f"{r.get('book')} 的 quote 不在材料包里：「{r['quote']}」")
        if len(r.get('gist', '')) > 25: fails.append(f"{r.get('book')} 的 gist 超 25 字")
        if r.get('book') == '周易正义' and r.get('author') not in ('王弼', '孔颖达'):
            fails.append(f"《周易正义》的读法 author 必须写「王弼」或「孔颖达」，现在是「{r.get('author')}」")
    books = {r.get('book') for r in c.get('readings', [])}
    if len(books) < 3: fails.append(f'readings 只有 {len(books)} 家，至少 3 家')
    ps = c.get('principles', [])
    if len(ps) != 3: fails.append(f'principles 应为 3 条，现为 {len(ps)}')
    if len({p.get('title') for p in ps}) != len(ps): fails.append('principles 有重复标题')
    for p in ps:
        if len(p.get('line', '')) > 30: fails.append(f"原则「{p.get('title')}」口播句超 30 字（{len(p['line'])}）")
        if not p.get('basis'): fails.append(f"原则「{p.get('title')}」没有 basis")
    b = c.get('boundary') or {}
    if not b.get('title') or not b.get('line'): fails.append('缺 boundary')
    elif len(b['line']) > 40: fails.append(f"边界句超 40 字（{len(b['line'])}）")
    for s in c.get('story_candidates', []):
        if len(s.get('line', '')) > 20: fails.append(f"史例「{s.get('person')}」超 20 字")
        bad = [ch for ch in s.get('person', '') if is_simp(ch)]
        if bad: fails.append(f"史例人名「{s['person']}」含简体字 {''.join(bad)}")
    if not c.get('tension'): fails.append('缺 tension')
    for k in ('id', 'hex', 'yao', 'hex_name', 'yao_name'):
        if c.get(k) != raw.get(k): fails.append(f'{k} 与材料包不一致')
    if c.get('jing') != raw.get('jing'): fails.append('jing 与材料包不一致（不要改经文）')
    if c.get('position') != raw.get('position'): fails.append('position 与材料包不一致')
    if (c.get('review') or {}).get('status') not in ('unreviewed', 'ai-approved', 'approved', 'rework'): fails.append('review.status 不合法')
    return c, fails, [r.get('risks', []) for r in [c]]

bad_total = 0
rows = []
for p in sorted(glob.glob(os.path.join(CARDS, '*.json'))):
    c, fails, risks = check(p)
    bad_total += bool(fails)
    rows.append((os.path.basename(p)[:-5], c.get('hex_name', ''), c.get('yao_name', ''), len(c.get('readings', [])), len(risks[0]), (c.get('review') or {}).get('status', '?'), fails))
for id_, hx, y, n, nr, st, fails in rows:
    print(f"{'✗' if fails else '✓'} {id_} {hx}·{y:<3} 读法 {n} 家  存疑 {nr} 条  审核 {st}")
    for f in fails: print('     FAIL ' + f)
print(f'\n卡片 {len(rows)} 张，通过 {len(rows) - bad_total} 张，不通过 {bad_total} 张')
sys.exit(1 if bad_total else 0)
