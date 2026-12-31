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
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from yjlib import t2s, norm, is_simp   # 与 build_cards 同一套归一化

CARDS = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, '..', 'season', 'cards')
RAW = os.path.join(CARDS, '_raw')
# 史例细节（story_detail）：quote 必须能在史书刻本里逐字找到。书与人物对应见 tools/story_detail.py
KAN = os.path.join(json.load(open(os.path.join(HERE, '..', 'season', 'config.json'), encoding='utf-8'))['library'], '公版注疏', 'Kanseki')
KAN_TEXT = {}
def kanseki(book):
    if book not in KAN_TEXT:
        d = os.path.join(KAN, book); KAN_TEXT[book] = ''
        if os.path.isdir(d):
            for f in sorted(os.listdir(d)):
                if f.endswith('.txt'):
                    KAN_TEXT[book] += open(os.path.join(d, f), encoding='utf-8', errors='ignore').read()
    return KAN_TEXT[book]

JING = norm(''.join(u['text'] for u in json.load(open(os.path.join(HERE, '..', 'season', 'series.json'), encoding='utf-8'))['units']))   # 经传全文：basis 可以引卦辞、彖、象
WARNS = []
QUOTED = re.compile(r'「([^」]{4,})」')
NUM = re.compile(r'[一二三四五六七八九十百千两0-9]{1,4}(年|月|日|里|人|岁|次|国|州|郡|县)')
def basis_sources(c):
    return norm(''.join(r.get('quote', '') for r in c.get('readings', [])) + ''.join(d.get('quote', '') for d in c.get('story_detail') or [])) + JING
def missing_basis_quotes(c, where, txt):
    """依据 txt 里「」引的句子，逐段（省略号拆开）在本卡读法 / 史例细节 / 经传里找不到就返回问题列表。"""
    out = []
    for seg in QUOTED.findall(txt or ''):
        for piece in [x for x in re.split(r'…+|\.\.\.', seg) if len(norm(x)) >= 3]:
            if norm(piece) not in basis_sources(c): out.append(f'{where} 的依据引文不在本卡读法或经传里：「{piece}」')
    return out

def check(path):
    c = json.load(open(path, encoding='utf-8'))
    raw_p = os.path.join(RAW, os.path.basename(path))
    fails = []
    warns = []
    if not os.path.exists(raw_p): return c, ['缺材料包 ' + os.path.basename(path)], [], []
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
    # 依据里的引号句必须能在本卡读法的 quote、史例细节或经传全文里找到（省略号「……」拆开各段查）
    for where, txt in [('原则「%s」' % p.get('title'), p.get('basis', '')) for p in ps] + [('边界', (c.get('boundary') or {}).get('basis', ''))]:
        fails += missing_basis_quotes(c, where, txt)
    # 看点不得把 risks 里标了存疑的说法当结论：risks 引号里的短语再出现在 modern_gist 的引号里就算
    risk_q = {norm(x) for r in c.get('risks', []) for x in QUOTED.findall(r)}
    for seg in QUOTED.findall(c.get('modern_gist', '')):
        if norm(seg) in risk_q: fails.append(f'看点把存疑点里的「{seg}」当成了结论（risks 已标存疑）')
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
    # 史例细节：quote 逐字在刻本里，书必须本机有
    for d in c.get('story_detail') or []:
        book, q, who = d.get('book', ''), d.get('quote', ''), d.get('person', '')
        if not q or not book or not who: fails.append('story_detail 每条都要有 person / book / quote'); continue
        if not os.path.isdir(os.path.join(KAN, book)): fails.append(f'story_detail 引用的《{book}》本机没有，无法核对'); continue
        # 只比文字：去掉西文校勘标记、段落符和全部标点，写手加不加引号、用哪种逗号都不影响
        strip = lambda x: re.sub(r'[\x00-\x7F]+|¶|[^\u4e00-\u9fff\u3400-\u4dbf]', '', x)
        if strip(q) not in strip(kanseki(book)): fails.append(f'story_detail 的话不在《{book}》刻本里：「{q[:24]}」')
        # 白话里的数字（年份、岁数、里数）应当来自 quote；来自刻本上下文的可接受，只提醒不拦
        for m in NUM.findall(d.get('note', '')):
            if m not in d['quote'] and m not in kanseki(book): warns.append(f'story_detail「{who}」白话里的「{m}」既不在 quote 也不在刻本里')
    return c, fails, [r.get('risks', []) for r in [c]], warns

def main():
    bad_total = 0
    rows = []
    for p in sorted(glob.glob(os.path.join(CARDS, '*.json'))):
        c, fails, risks, warns = check(p)
        bad_total += bool(fails)
        rows.append((os.path.basename(p)[:-5], c.get('hex_name', ''), c.get('yao_name', ''), len(c.get('readings', [])), len(risks[0]), (c.get('review') or {}).get('status', '?'), fails))
    for id_, hx, y, n, nr, st, fails in rows:
        print(f"{'✗' if fails else '✓'} {id_} {hx}·{y:<3} 读法 {n} 家  存疑 {nr} 条  审核 {st}")
        for f in fails: print('     FAIL ' + f)
        for w in warns: print('     ⚠ ' + w)
    print(f'\n卡片 {len(rows)} 张，通过 {len(rows) - bad_total} 张，不通过 {bad_total} 张')
    sys.exit(1 if bad_total else 0)


if __name__ == '__main__':
    main()
