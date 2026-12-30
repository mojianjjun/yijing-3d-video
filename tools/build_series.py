"""
生成全书目录 season/series.json 和共用卦表 season/cast.json。

全书每一条经文、每一段传都有唯一编号（unit id），并映射到集：
  短视频（逐爻主线）：ep{卦序}{爻序两位}，如 ep101 = 乾初九 … ep106 = 乾上九；用九 ep100、用六 ep200
                      卦辞、彖传、大象并入该卦初爻那一集；小象、文言随爻
  长视频（精讲线）  ：L{卦序三位} 每卦一集；传专题 LW（文言）、LX1/LX2（系辞上下）、LS（说卦）、LU（序卦）、LZ（杂卦），
                      系辞按每 12 句一集切分
每个单元带 status（none / card / script / video），供进度台账和一致性校验用。

用法：python build_series.py   （在技能根目录的 tools/ 下运行即可）
"""
import json, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, '..')
DATA = os.path.join(ROOT, 'template', 'src', 'data')
OUT = os.path.join(ROOT, 'season')

hex_src = open(os.path.join(DATA, 'hexagrams.ts'), encoding='utf-8').read()
tri_src = open(os.path.join(DATA, 'trigrams.ts'), encoding='utf-8').read()
yz_src = open(os.path.join(DATA, 'yizhuan.ts'), encoding='utf-8').read()

def ts_str(s):  # 去掉 TS 字符串引号并还原转义
    return s[1:-1].replace("\\'", "'").replace('\\\\', '\\') if s.startswith("'") else s
def ts_arr(block):  # 解析 [ 'a', 'b' ] 形式的字符串数组
    return [ts_str(x) for x in re.findall(r"'((?:[^'\\]|\\.)*)'", block)]

HEX = {}
for m in re.finditer(r"\{ num: (\d+), name: '([^']+)', simplified: '([^']+)', title: '([^']+)', lines: \[([^\]]+)\]", hex_src):
    n = int(m.group(1)); HEX[n] = {'name': ts_str(m.group(2)), 'simplified': ts_str(m.group(3)), 'title': ts_str(m.group(4)),
                                  'lines': ''.join(c.strip() for c in m.group(5).split(','))}
    ym = re.search(r"num: %d,.*?yao: \[([^\]]*)\](?:, extra: \{ name: '([^']+)', text: '([^']+)' \})?" % n, hex_src, re.S)
    HEX[n]['yao'] = ts_arr(ym.group(1))
    HEX[n]['extra'] = {'name': ts_str(ym.group(2)), 'text': ts_str(ym.group(3))} if ym.group(2) else None
assert len(HEX) == 64
by_lines = {h['lines']: n for n, h in HEX.items()}
NAT_LINE = dict(zip([''.join(x.strip() for x in v.split(',')) for v in re.findall(r'lines: \[([^\]]+)\]', tri_src)], re.findall(r"nature: '([^']+)'" , tri_src)))
NAME_LINE = dict(zip([''.join(x.strip() for x in v.split(',')) for v in re.findall(r'lines: \[([^\]]+)\]', tri_src)], re.findall(r"name: '([^']+)'" , tri_src)))
NATURE2TRI = {ts_str(v): k for k, v in re.findall(r"(\w+): \{ key: '\w+', name: '[^']+', symbol: '[^']+', nature: '([^']+)'", tri_src)}
NATURE2TRI = {v: k for k, v in zip(re.findall(r"key: '(\w+)'", tri_src), re.findall(r"nature: '([^']+)'", tri_src))}
TRI_NAME = dict(zip(re.findall(r"key: '(\w+)'", tri_src), re.findall(r"name: '([^']+)'", tri_src)))

def split_title(n):
    t = HEX[n]['title']
    if n in (1, 2, 29, 30, 51, 52, 57, 58):        # 八纯卦写作「乾為天」
        return t[0], t[0]
    return t[0], t[1]                               # 其余：首字是上卦之象，次字是下卦之象（「水雷屯」= 坎上震下）
def cuo(n):   # 错卦：六爻阴阳全变
    return by_lines.get(''.join('1' if c == '0' else '0' for c in HEX[n]['lines']))
def zong(n):  # 综卦：六爻倒序
    return by_lines.get(HEX[n]['lines'][::-1])

# 易传
def ts_map(name):
    m = re.search(r'export const %s: Record<number, string> = \{(.*?)\n\};' % name, yz_src, re.S)
    return {int(a): ts_str(b) for a, b in re.findall(r'^\s+(\d+): \'((?:[^\'\\]|\\.)*)\',', m.group(1), re.M)}
TUAN, DAXIANG = ts_map('TUAN'), ts_map('DAXIANG')
m = re.search(r'export const XIAOXIANG: Record<number, Record<number, string>> = \{(.*?)\n\};', yz_src, re.S)
XIAOXIANG = {int(a): {int(k): ts_str(v) for k, v in re.findall(r'(\d+): \'((?:[^\'\\]|\\.)*)\'', body)} for a, body in re.findall(r'^\s+(\d+): \{ (.*?) \},', m.group(1), re.M)}
m = re.search(r'export const WENYAN: Record<number, string\[]> = \{(.*?)\n\};', yz_src, re.S)
WENYAN = {int(a): ts_arr(body) for a, body in re.findall(r'^\s+(\d+): \[(.*?)\n\s+\],', m.group(1), re.S | re.M)}
PARTS = {}
for key in ('xici-上', 'xici-下', 'shuogua', 'xugua', 'zagua'):
    mm = re.search(r"key: '" + re.escape(key) + r"', name: '([^']+)', text: '((?:[^'\\]|\\.)*)', sentences: \[(.*?)\n\s+\] \}", yz_src, re.S)
    PARTS[key] = {'name': ts_str(mm.group(1)), 'text': ts_str(mm.group(2)), 'sentences': ts_arr(mm.group(3))}
assert len(TUAN) == 64 and sum(len(v) for v in XIAOXIANG.values()) == 386 and set(WENYAN) == {1, 2}, '易传数据不完整，先跑 build_yizhuan.py'

POS = ['初', '二', '三', '四', '五', '上']
def yao_name(n, k):
    if k == 0: return HEX[n]['extra']['name']
    yang = HEX[n]['lines'][k - 1] == '1'
    return f"{POS[k-1]}{'九' if yang else '六'}" if k in (1, 6) else f"{'九' if yang else '六'}{POS[k-1]}"
def short_ep(n, k): return f"ep{n}{k:02d}"

units, episodes_s, episodes_l = [], {}, {}

def add(u):
    units.append(u)
def new_status(): return {'card': 'none', 'script': 'none', 'video': 'none'}

# —— 经：卦辞、爻；传：彖、大象、小象、文言 ——
for n in range(1, 65):
    h = HEX[n]
    # 上下卦直接按爻推（以爻为准，不从卦名拆字；纯卦名首字是卦名不是自然象）
    up = NAT_LINE[h['lines'][3:]]; lo = NAT_LINE[h['lines'][:3]]
    cast = {'num': n, 'name': h['name'], 'simplified': h['simplified'], 'title': h['title'], 'lines': h['lines'],
            'upper': {'trigram': up, 'name': NAME_LINE[h['lines'][3:]]},
            'lower': {'trigram': lo, 'name': TRI_NAME.get(NATURE2TRI.get(lo, ''), '')},
            'cuo': cuo(n), 'zong': zong(n)}
    h['cast'] = cast
    # 卦辞
    first = short_ep(n, 1)
    add({'id': f'g{n:03d}', 'kind': 'guaci', 'hex': n, 'yao': None, 'text': re.sub(r'^[^：]+：', '', ts_str(re.search(r"num: %d,.*?guaci: '([^']*)'" % n, hex_src).group(1))), 'short_ep': first, 'long_ep': f'L{n:03d}', 'status': new_status()})
    # 彖传、大象
    add({'id': f't{n:03d}', 'kind': 'tuan', 'hex': n, 'yao': None, 'text': TUAN[n], 'short_ep': first, 'long_ep': f'L{n:03d}', 'status': new_status()})
    add({'id': f'd{n:03d}', 'kind': 'daxiang', 'hex': n, 'yao': None, 'text': DAXIANG[n], 'short_ep': first, 'long_ep': f'L{n:03d}', 'status': new_status()})
    # 爻 + 小象
    ks = [1, 2, 3, 4, 5, 6] + ([0] if h['extra'] else [])
    for idx, k in enumerate(ks, start=1):
        text = h['extra']['text'] if k == 0 else h['yao'][idx - 1]
        ep = short_ep(n, k)
        add({'id': f'y{n:03d}-{k}', 'kind': 'yao', 'hex': n, 'yao': k, 'name': yao_name(n, k), 'text': text, 'short_ep': ep, 'long_ep': f'L{n:03d}', 'status': new_status()})
        if k in XIAOXIANG.get(n, {}):
            add({'id': f'x{n:03d}-{k}', 'kind': 'xiaoxiang', 'hex': n, 'yao': k, 'text': XIAOXIANG[n][k], 'short_ep': ep, 'long_ep': f'L{n:03d}', 'status': new_status()})
        episodes_s[ep] = {'id': ep, 'kind': 'yao', 'hex': n, 'yao': k, 'name': yao_name(n, k), 'units': [f'y{n:03d}-{k}', f'x{n:03d}-{k}'], 'status': new_status()}
    # 文言
    for j, para in enumerate(WENYAN.get(n, []), start=1):
        add({'id': f'w{n:03d}-{j}', 'kind': 'wenyan', 'hex': n, 'yao': None, 'text': para, 'short_ep': None, 'long_ep': f'LW{n:02d}', 'status': new_status()})
    episodes_l[f'L{n:03d}'] = {'id': f'L{n:03d}', 'kind': 'hexagram', 'hex': n, 'name': h['title'], 'units': [f'g{n:03d}', f't{n:03d}', f'd{n:03d}'] + [f'y{n:03d}-{k}' for k in ks] + [f'x{n:03d}-{k}' for k in ks if k in XIAOXIANG.get(n, {})] + [f'w{n:03d}-{j}' for j in range(1, len(WENYAN.get(n, [])) + 1)], 'status': new_status()}
    if WENYAN.get(n):
        episodes_l[f'LW{n:02d}'] = {'id': f'LW{n:02d}', 'kind': 'wenyan', 'hex': n, 'name': f"文言傳 · {h['name']}", 'units': [f'w{n:03d}-{j}' for j in range(1, len(WENYAN[n]) + 1)], 'status': new_status()}

# —— 传：系辞、说卦、序卦、杂卦：按句成单元，长视频每 12 句一集 ——
PREFIX = {'xici-上': ('X1', 'lx1'), 'xici-下': ('X2', 'lx2'), 'shuogua': ('S', 'ls'), 'xugua': ('U', 'lu'), 'zagua': ('Z', 'lz')}
for key, p in PARTS.items():
    code, upre = PREFIX[key]
    per = 12
    for j, s in enumerate(p['sentences'], start=1):
        epn = 1 if key not in ('xici-上', 'xici-下') else (j - 1) // per + 1
        lep = f'L{code}-{epn:02d}' if key in ('xici-上', 'xici-下') else f'L{code}'
        add({'id': f'{upre}-{j:03d}', 'kind': key, 'part': key, 'index': j, 'text': s, 'short_ep': None, 'long_ep': lep, 'status': new_status()})
        episodes_l[lep] = {'id': lep, 'kind': key, 'name': p['name'] + (f' · 第 {epn} 集' if key in ('xici-上', 'xici-下') else ''), 'units': episodes_l.get(lep, {}).get('units', []) + [f'{upre}-{j:03d}'], 'status': new_status()}

ids = [u['id'] for u in units]
assert len(ids) == len(set(ids)), '单元编号重复'
all_eps = {**episodes_s, **episodes_l}
for e in all_eps.values():
    for uid in e['units']: assert uid in ids, f'{e["id"]} 引用了不存在的单元 {uid}'
u_by_id = {u['id']: u for u in units}
for u in units:
    if u.get('short_ep'): assert u['id'] in episodes_s[u['short_ep']]['units'] or u['kind'] in ('guaci', 'tuan', 'daxiang', 'xiaoxiang'), u['id']

# —— 篇章与全书导览（依据 season/plan/全书总规划.md；篇章按《序卦传》的转折切）——
CHAPTERS = [('一', '天地之始', [1, 2, 3, 4]), ('二', '争与合', [5, 6, 7, 8, 9, 10]), ('三', '通塞之际', [11, 12, 13, 14, 15, 16]),
            ('四', '坏与修', [17, 18, 19, 20, 21, 22, 23, 24]), ('五', '养与过', [25, 26, 27, 28, 29, 30]),
            ('六', '人伦之始', [31, 32, 33, 34, 35, 36]), ('七', '家与乖', [37, 38, 39, 40]), ('八', '损益决遇', [41, 42, 43, 44, 45, 46]),
            ('九', '困井革鼎', [47, 48, 49, 50, 51, 52]), ('十', '进归丰旅', [53, 54, 55, 56, 57, 58]), ('十一', '终而复始', [59, 60, 61, 62, 63, 64])]
assert sorted(h for _, _, hs in CHAPTERS for h in hs) == list(range(1, 65)), '篇章没有不重不漏地覆盖 64 卦'
lu_units = sorted([u for u in units if u['kind'] == 'xugua'], key=lambda u: u['index'])
def lu_start(h):
    if h in (1, 2): return 0
    if h == 31: return next(i for i, u in enumerate(lu_units) if u['id'] == 'lu-045')   # 下经起首「有天地然後有萬物…」就是咸的序卦条，原文无「受之以《咸》」
    nm = HEX[h]['name']          # 卦名全名（噬嗑、同人、既濟都不是单字）
    hit = [i for i, u in enumerate(lu_units) if f'受之以《{nm}》' in u['text']] or [i for i, u in enumerate(lu_units) if f'《{nm}》' in u['text']]
    return hit[0] if hit else None
chapters, overviews = [], []
for ci, (num, name, hs) in enumerate(CHAPTERS):
    def bound(i):                                   # 本篇起点：本篇首卦的序卦条；找不到（如咸，原文无「受之以咸」）就取上一篇终点之后
        v = lu_start(CHAPTERS[i][2][0]); return v if v is not None else (bound(i - 1) + 0 if i else 0)
    starts = [lu_start(hs_[0]) for _, _, hs_ in CHAPTERS]
    for i in range(len(starts) - 1, -1, -1):        # 从后往前补 None：等于后一篇起点（最后一篇用总长度）
        if starts[i] is None: starts[i] = starts[i + 1] if i + 1 < len(starts) else len(lu_units)
    for i in range(1, len(starts)):                 # 再从前往后保证单调：起点不得早于上一篇起点
        starts[i] = max(starts[i], starts[i - 1])
    start = starts[ci]; end = starts[ci + 1] if ci + 1 < len(CHAPTERS) else len(lu_units)
    chapters.append({'num': num, 'name': name, 'hexes': hs, 'part': '上经' if hs[0] <= 30 else '下经',
                     'xugua_units': [u['id'] for u in lu_units[start:end]], 'overview': f'OV-{ci + 1:02d}'})
    overviews.append({'id': f'OV-{ci + 1:02d}', 'kind': 'overview', 'chapter': num, 'name': f'第{num}篇 · {name}', 'minutes': '2–3', 'status': new_status()})
overviews = [{'id': 'OV-ALL', 'kind': 'overview', 'chapter': None, 'name': '全书总览 · 64 卦是一张什么图', 'minutes': '3', 'status': new_status()},
             {'id': 'OV-UP', 'kind': 'overview', 'chapter': '上经', 'name': '上经 · 天地与秩序', 'minutes': '2', 'status': new_status()},
             {'id': 'OV-DOWN', 'kind': 'overview', 'chapter': '下经', 'name': '下经 · 人与关系', 'minutes': '2', 'status': new_status()}] + overviews

os.makedirs(OUT, exist_ok=True)
series = {
    'title': '《周易》全书视频 · 总目录',
    'version': 2,
    'generated_by': 'tools/build_series.py',
    'rules': {
        'short': '逐爻主线：ep{卦序}{爻序两位}；卦辞、彖传、大象并入该卦初爻集；小象随爻',
        'long': '精讲线：L{卦序三位} 每卦一集；文言 LW，系辞 LX1 / LX2 每 12 句一集，说卦 LS、序卦 LU、杂卦 LZ',
        'overview': '全书导览：OV-ALL 总览、OV-UP / OV-DOWN 上下经、OV-01…11 篇首，1–3 分钟，内容来自 season/plan/；序卦传专题按篇拆，每篇一集，归该篇导览之后',
        'status': 'none 未开始 / card 已建爻卡 / script 已写剧本 / video 已出片',
    },
    'counts': {
        'units': len(units), 'guaci': 64, 'yao': sum(1 for u in units if u['kind'] == 'yao'), 'tuan': 64, 'daxiang': 64,
        'xiaoxiang': sum(1 for u in units if u['kind'] == 'xiaoxiang'), 'wenyan': sum(1 for u in units if u['kind'] == 'wenyan'),
        'short_episodes': len(episodes_s), 'long_episodes': len(episodes_l), 'overviews': len(overviews), 'chapters': len(chapters),
    },
    'episodes_short': list(episodes_s.values()), 'episodes_long': list(episodes_l.values()), 'episodes_overview': overviews,
    'chapters': chapters, 'units': units,
}
json.dump(series, open(os.path.join(OUT, 'series.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
json.dump({'_说明': '《周易》全季共用卦表：64 卦的上下卦、错卦、综卦、六爻。各集从这里取卦信息，不要各写各的。', 'hexagrams': [HEX[n]['cast'] for n in range(1, 65)]},
          open(os.path.join(OUT, 'cast.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)

c = series['counts']
print(f"单元 {c['units']}：卦辞 {c['guaci']}、爻 {c['yao']}、彖 {c['tuan']}、大象 {c['daxiang']}、小象 {c['xiaoxiang']}、文言 {c['wenyan']}、"
      f"系辞及三卦 {sum(1 for u in units if u['kind'] in PARTS)}")
print(f"短视频 {c['short_episodes']} 集（386 爻）；长视频 {c['long_episodes']} 集（64 卦 + 文言 2 + " + '、'.join(f"{k} {(len(PARTS[k]['sentences']) - 1) // 12 + 1 if k.startswith('xici') else 1}" for k in PARTS) + '）')
print(f"篇章 {c['chapters']}，导览 {c['overviews']} 集；各篇序卦传单元数：" + ' '.join(f"{ch['num']}:{len(ch['xugua_units'])}" for ch in chapters))
print('错综卦全部可解析：', all(HEX[n]['cast']['cuo'] and HEX[n]['cast']['zong'] for n in HEX))
print('样例：', json.dumps(HEX[3]['cast'], ensure_ascii=False))
