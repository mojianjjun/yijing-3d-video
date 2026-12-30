"""
爻卡第一步：把某一爻在资料库里的原始材料切出来，写成 season/cards/_raw/<卦序>-<爻序>.json。
第二步（AI 压成卡片）见 references/card-guide.md；人工审卡后存为 season/cards/<卦序>-<爻序>.json。

定位方法（2026-12-28 实测六家注疏）：注文都紧跟在爻辞原文后面，所以按「爻题 + 爻辞」整句去搜，
比只搜爻题可靠得多。无标点的书（程传、集注）原样切出，压卡时由 AI 断句。

用法：
  python build_cards.py 1 1-6          乾卦初九到上九
  python build_cards.py 1-2 all        乾坤两卦全部爻
  python build_cards.py all            全书 386 爻（原始材料包，不压卡）
"""
import argparse, json, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, '..')
ROOT_DIR = ROOT
SEASON = os.path.join(ROOT, 'season')
config = json.load(open(os.path.join(SEASON, 'config.json'), encoding='utf-8'))
LIB = config['library']
BOOKS = config['cardSources']['books']
AUTHORS = {'周易正义': '王弼（注）/ 孔颖达（疏）', '伊川易传': '程颐', '周易本义': '朱熹', '御纂周易折中': '李光地等', '周易集注': '来知德', '周易尚氏学': '尚秉和'}
def mark_zhengyi(text):
    """《周易正义》是两个人的东西：王弼的注 + 孔颖达的疏。原文以「[疏]」为界，
    切出来时把界线标明白，写卡时归属只能二选一，不再出现「王弼、孔颖达」混署。"""
    if '[疏]' not in text: return text
    head, _, tail = text.partition('[疏]')
    return '〔王弼注〕' + head.strip() + ' 〔孔颖达疏〕' + tail.strip()


sys.path.insert(0, HERE)
from yjlib import t2s, strip, VARIANT, VARIANT_ID, PUNCT   # 归一化规则只此一份（与 verify_cards 共用）

# —— 全书数据（从 series.json 取，它是数据表的镜像）——
series = json.load(open(os.path.join(SEASON, 'series.json'), encoding='utf-8'))
U = {u['id']: u for u in series['units']}
def unit(n, k): return U[f'y{n:03d}-{k}']

# —— 书全文（缓存）——
_text = {}
CACHE_DIR = os.path.join(SEASON, 'cards', '_raw', '.cache')      # 随材料包一起，不进仓库
# 兜底源：殆知阁的电子版有整卦缺失（如《本义》缺贲卦），同一本书在 维基文库/<书名>/ 下有补本时，
# 把补本拼在主本后面一起定位；切到补本里的条目会标 fallback=True，材料包里注明来源
FALLBACK = {'周易本义': '周易本义'}
def book_text(b):
    """书全文的归一结果（逐字转简体、去标点空白 + 到原文的位置映射）。
    六本书约 130 万字逐字转换要几十秒，结果只和源文件有关，所以按文件修改时间缓存到磁盘。"""
    if b in _text:
        return _text[b]
    src = os.path.join(LIB, '公版注疏', '殆知阁', b + '.txt')
    raw = open(src, encoding='utf-8', errors='ignore').read()
    srcs = [(src, len(raw))]
    fb_dir = os.path.join(LIB, '公版注疏', '维基文库', FALLBACK.get(b, ''))
    if b in FALLBACK and os.path.isdir(fb_dir):
        for f in sorted(os.listdir(fb_dir)):
            if f.endswith('.txt'):
                t = open(os.path.join(fb_dir, f), encoding='utf-8', errors='ignore').read()
                srcs.append((os.path.join(fb_dir, f), len(t))); raw += '\n' + t
    primary_len = srcs[0][1]
    os.makedirs(CACHE_DIR, exist_ok=True)
    cache = os.path.join(CACHE_DIR, b + '.pkl')
    mtime = [(os.path.getmtime(p), n) for p, n in srcs]
    if os.path.exists(cache):
        try:
            import pickle
            c = pickle.load(open(cache, 'rb'))
            if c.get('mtime') == mtime and c.get('variant') == VARIANT_ID:
                _text[b] = (raw, c['flat'], c['posmap'], primary_len); return _text[b]
        except Exception:
            pass                                   # 缓存坏了就当没有，重算
    flat, posmap = [], []
    for i, ch in enumerate(raw):
        if ch.isspace() or ch in PUNCT:
            continue
        for c in t2s(ch).translate(VARIANT):
            flat.append(c); posmap.append(i)
    import pickle
    _text[b] = (raw, ''.join(flat), posmap, primary_len)
    pickle.dump({'mtime': mtime, 'variant': VARIANT_ID, 'flat': _text[b][1], 'posmap': posmap}, open(cache, 'wb'))
    return _text[b]

def key_of(n, k):
    return strip(t2s(unit(n, k)['name'] + unit(n, k)['text'])).translate(VARIANT)      # 爻题 + 爻辞，如「初九潜龙勿用」

def all_hits(flat, key):
    hits = [m.start() for m in re.finditer(re.escape(key), flat)]
    if not hits:                                   # 没命中：退一步只搜「爻题 + 爻辞前两字」
        m0 = re.match(r'^(初[九六]|[九六][二三四五]|上[九六]|用[九六])', key)
        short = key[:len(m0.group(0)) + 2] if m0 else key[:4]
        hits = [m.start() for m in re.finditer(re.escape(short), flat)]
    if not hits:                                   # 已知异文：革六二「己日 / 已日」、复初九「祇 / 祗」
        for a, b in (('己日', '已日'), ('祇', '祗'), ('已日', '己日'), ('祗', '祇')):
            if a in key:
                hits = [m.start() for m in re.finditer(re.escape(key.replace(a, b)), flat)]
                if hits: break
    return hits

def excerpts(n, k):
    """切出某一爻在六家注疏里的原文。
    定位规则：这一爻的条目前后 12000 字内要有本卦更早、更晚的爻为证（初爻只看后面，末爻只看前面）。
    电子版书里同一句爻辞会在别处被引用（折中坤卦六二引「九五飞龙在天」），
    也有整条缺失的（折中乾卦缺九五）——夹不进前后之间的一律不算，如实报缺。"""
    out = []
    order = [k for k in range(1, 7) if f'y{n:03d}-{k}' in U] + ([0] if n in (1, 2) else [])
    i = order.index(k)
    prev_k = order[i - 1] if i > 0 else None
    next_k = order[i + 1] if i + 1 < len(order) else None
    for b in BOOKS:
        try:
            raw, flat, posmap, primary_len = book_text(b)
        except FileNotFoundError:
            out.append({'book': b, 'author': AUTHORS.get(b, ''), 'found': False, 'note': '缺文件'}); continue
        hits = all_hits(flat, key_of(n, k))
        # 前后各 12000 字内要有本卦更早 / 更晚的爻（不限定紧邻的那条：电子版常整条缺失，不能连坐）
        before = [q for kk in order[:i] for q in all_hits(flat, key_of(n, kk))]
        after = [q for kk in order[i + 1:] for q in all_hits(flat, key_of(n, kk))]
        pos = end = None
        # 用九 / 用六（k=0）在电子版里常丢了爻辞标题行，只剩「本义 用九，……」：按小标题起头处回退定位
        if k == 0:                                   # 远处的引用过不了邻居校验，回退位置能通过，所以并入候选一起筛
            hits = hits + [m.end() for m in re.finditer(r'(本义|程传|集说)[，、]?' + re.escape(unit(n, 0)['name']), flat) if m.end() not in hits]
        last_pair = k in (5, 6) and order and order[-1] == 0        # 上九 / 上六：后面是用九 / 用六，不再要求后面有爻为证
        for h in hits:
            if any(h - 12000 <= q < h for q in before) or prev_k is None:
                if last_pair or next_k is None or any(h < q <= h + 12000 for q in after):
                    pos = h
                    end = min((q for q in after if q > h), default=None) if (next_k and not last_pair) else None
                    break
        if pos is None:
            out.append({'book': b, 'author': AUTHORS.get(b, ''), 'found': False,
                        'note': '未定位到该爻条目（须有本卦相邻的爻为证；电子版可能缺此条），需人工找'}); continue
        end = end if end else min(len(flat), pos + 1500)
        r0, r1 = posmap[pos], posmap[min(end, len(posmap) - 1)]      # 映射回原文，保留标点
        text = re.sub(r'\s+', ' ', raw[r0:r1]).strip()
        if b == '周易正义': text = mark_zhengyi(text)
        punct = len(re.findall(r'[，。；：？！]', text)) / max(1, len(text)) * 100
        fb = r0 >= primary_len
        out.append({'book': b, 'author': AUTHORS.get(b, ''), 'found': True, 'pos': r0, 'hits': len(hits),
                    'punctuated': punct >= 2, 'chars': len(text), 'text': text[:2600],
                    **({'fallback': True, 'note': '取自维基文库四库本（殆知阁电子本缺此卦）'} if fb else {})})
    return out

def modern(n, k):
    y = unit(n, k)
    man = json.load(open(os.path.join(LIB, '_manifest.json'), encoding='utf-8'))
    name = re.sub(r'^[^：：]+[：：]', '', y['name']) if '：' in y['name'] else y['name']
    yname = y['name'] if k else '用九'
    key = strip(t2s(y['text']))[:8]
    hits = [m for m in man if m['source'] == '国学梦' and '卦故事' in m['title'] and key in strip(t2s(m['title']))]
    bad = [m for m in man if m['source'] == '国学梦' and any(w in m['title'] for w in ('运势', '财运', '婚姻')) and key in strip(t2s(m['title']))]
    return {'story': [{'title': m['title'], 'file': m['file'], 'chars': m['chars']} for m in hits[:1]],
            'excluded_fortune_pages': len(bad),
            'note': '国学梦内容有版权：只看观点和故事梗概，不抄文字；运势、财运、婚姻类页面已排除'}

POS = ['初', '二', '三', '四', '五', '上']
def position(n, k):
    """爻位关系：确定性计算，与渲染层 relations.ts 同一套规则。用九 / 用六（k=0）不适用。"""
    if k == 0: return None
    cast = json.load(open(os.path.join(SEASON, 'cast.json'), encoding='utf-8'))['hexagrams']
    h = next(x for x in cast if x['num'] == n); lines = [int(c) for c in h['lines']]
    yang = lines[k - 1] == 1
    dw = lines[k - 1] == (1 if k % 2 == 1 else 0)
    pair = {1: 4, 2: 5, 3: 6, 4: 1, 5: 2, 6: 3}[k]
    ying = lines[k - 1] != lines[pair - 1]
    rel = []
    if k < 6 and lines[k - 1] == 0 and lines[k] == 1: rel.append('乘刚（阴爻在阳爻之上）')
    if k > 1 and lines[k - 2] == 1 and lines[k - 1] == 0: rel.append('承阳（阴爻在阳爻之下）')
    cuo = next(x for x in cast if x['num'] == h['cuo']); zong = next(x for x in cast if x['num'] == h['zong'])
    _v = '九' if lines[pair - 1] else '六'
    yname = f'{POS[pair - 1]}{_v}' if pair in (1, 6) else f'{_v}{POS[pair - 1]}'   # 与之相应的爻题：初九 / 九四
    _v = '九' if lines[pair - 1] else '六'
    yname = f'{POS[pair - 1]}{_v}' if pair in (1, 6) else f'{_v}{POS[pair - 1]}'   # 与之相应的爻题：初九 / 九四
    return {'yang': yang, 'dangwei': dw, 'zhong': k in (2, 5), 'zhongzheng': k in (2, 5) and dw,
            'ying': {'with': pair, 'has': ying, 'name': yname},
            'cheng_cheng': rel, 'cuo': cuo['name'], 'zong': zong['name'],
            'summary': f"{'阳' if yang else '阴'}爻，{'当位' if dw else '不当位'}{'，得中' if k in (2, 5) else ''}；与{yname}{'有应' if ying else '无应'}" + ('；' + '，'.join(rel) if rel else '')}

def raw_card(n, k):
    y = unit(n, k)
    hx = next(h for h in json.load(open(os.path.join(SEASON, 'cast.json'), encoding='utf-8'))['hexagrams'] if h['num'] == n)
    xx = U.get(f'x{n:03d}-{k}'); wy = [u['text'] for u in series['units'] if u['kind'] == 'wenyan' and u['hex'] == n and strip(y['text'])[2:] in strip(u['text'])]
    tuan = U.get(f't{n:03d}')
    return {'id': f'{n:03d}-{k}', 'hex': n, 'yao': k, 'hex_name': hx['name'], 'hex_title': hx['title'], 'yao_name': y['name'],
            'upper': hx['upper'], 'lower': hx['lower'], 'cuo': hx['cuo'], 'zong': hx['zong'],
            'jing': {'yao': y['text'], 'xiaoxiang': xx['text'] if xx else None, 'wenyan': wy, 'tuan': tuan['text'] if tuan and k == 1 else None},
            'position': position(n, k),
            'excerpts': excerpts(n, k), 'modern': modern(n, k),
            '_说明': '原始材料包。下一步按 references/card-guide.md 压成卡片；刻本异体字请按上下文读。'}

ap = argparse.ArgumentParser()
ap.add_argument('hexs')           # 1 | 1-2 | all
ap.add_argument('yaos', nargs='?', default='1-6')   # 1 | 1-6 | all
a = ap.parse_args()
hexes = range(1, 65) if a.hexs == 'all' else range(int(a.hexs.split('-')[0]), int(a.hexs.split('-')[-1]) + 1)
def yaos(n):
    if a.yaos == 'all': return ([0] if n in (1, 2) else []) + list(range(1, 7))
    if '-' in a.yaos: l, r = a.yaos.split('-'); return list(range(int(l), int(r) + 1))
    return [int(a.yaos)]
outdir = os.path.join(SEASON, 'cards', '_raw'); os.makedirs(outdir, exist_ok=True)
tot = found = 0
for n in hexes:
    for k in yaos(n):
        if f'y{n:03d}-{k}' not in U: continue
        rc = raw_card(n, k)
        json.dump(rc, open(os.path.join(outdir, f'{n:03d}-{k}.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        f = sum(1 for e in rc['excerpts'] if e['found']); tot += 6; found += f
        miss = [e['book'] for e in rc['excerpts'] if not e['found']]
        print(f"{rc['id']} {rc['hex_name']}·{rc['yao_name']:<4} 六家命中 {f}/6{'  缺：' + '、'.join(miss) if miss else ''}  国学梦故事 {'有' if rc['modern']['story'] else '无'}")
print(f'\n原始材料包 {len([f for f in os.listdir(outdir) if f.endswith(".json")])} 个，写入 {outdir}；六家定位命中 {found}/{tot}')
# 定位报告：各书命中数、每爻可用家数分布、不足四家需人工找书的爻。selftest 与文档引用它，每次运行自动刷新
import collections, datetime
bybook = collections.Counter(); total = collections.Counter(); per = {}; few = []
for f in sorted(os.listdir(outdir)):
    if not f.endswith('.json'): continue
    d = json.load(open(os.path.join(outdir, f), encoding='utf-8')); n = 0
    for e in d['excerpts']:
        total[e['book']] += 1
        if e.get('found'): bybook[e['book']] += 1; n += 1
    per[d['id']] = n
    if n < 4: few.append({'id': d['id'], 'name': d['hex_name'] + '·' + d['yao_name'], 'books': n, 'yao_text': d['jing']['yao']})
rep = {'generated': datetime.date.today().isoformat(),
       'rule': '爻条目前后 12000 字内须有本卦更早、更晚的爻为证；用九用六可按「本义用九」小标题回退',
       'by_book': {b: {'found': bybook[b], 'total': total[b]} for b in total},
       'total_found': sum(bybook.values()), 'total': sum(total.values()),
       'per_yao': dict(sorted(collections.Counter(per.values()).items(), reverse=True)), 'few': few,
       'note': '缺失多为电子版的异体字、缺条、重复录入（如折中缺乾九五、说卦重复一句）；长尾问题，不值得逐个追。不足四家的爻建卡时人工翻书补。'}
os.makedirs(os.path.join(ROOT_DIR, 'data'), exist_ok=True)
json.dump(rep, open(os.path.join(ROOT_DIR, 'data', 'locate-report.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print(f'定位报告已刷新：data/locate-report.json（不足四家的爻 {len(few)} 个）')
