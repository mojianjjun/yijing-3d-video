"""
卦级规划：每一卦一份 season/plan/HHH.json，是整本书与单集之间的桥。
写某一卦的剧本前必须先有它（season_check 会拦）。

  python plan_hex.py new 3 4            按目录生成规划骨架（卦辞、彖、大象、序卦前后条、六爻递进占位），卦眼与递进由 AI 填
  python plan_hex.py check [卦号…]      校验：字段齐全、递进步数与爻数一致、强弱爻合法、序卦条目存在
  python plan_hex.py show 1             打印一份规划

字段：
  eye        卦眼：一句话说这一卦是什么处境
  master     卦主：哪一爻是主（爻序号，0 = 用九/用六）
  chapter    属于第几篇（见 全书总规划.md）
  steps      六爻递进：每爻一步，连成一条曲线 [{yao, word, line}]
  xugua      序卦传依据：{from: lu 单元, to: lu 单元, why: 一句白话}
  strong / weak   强爻（值得单出短视频）/ 弱爻（宜并入精讲）
  structure  每爻建议的结构型（misread / debate / failure），script_from_card 用
"""
import json, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.normpath(os.path.join(HERE, '..'))
SEASON = os.path.join(ROOT, 'season'); PLAN = os.path.join(SEASON, 'plan')
series = json.load(open(os.path.join(SEASON, 'series.json'), encoding='utf-8'))
U = {u['id']: u for u in series['units']}
CHAPTERS = {'一': [1, 2, 3, 4], '二': [5, 6, 7, 8, 9, 10], '三': [11, 12, 13, 14, 15, 16], '四': [17, 18, 19, 20, 21, 22, 23, 24], '五': [25, 26, 27, 28, 29, 30],
            '六': [31, 32, 33, 34, 35, 36], '七': [37, 38, 39, 40], '八': [41, 42, 43, 44, 45, 46], '九': [47, 48, 49, 50, 51, 52], '十': [53, 54, 55, 56, 57, 58], '十一': [59, 60, 61, 62, 63, 64]}
XU = sorted([u for u in series['units'] if u['kind'] == 'xugua'], key=lambda u: u['id'])
def chapter_of(h): return next(k for k, v in CHAPTERS.items() if h in v)
def plan_path(h): return os.path.join(PLAN, f'{h:03d}.json')
def skeleton(h):
    name = next(e['name'] for e in series['episodes_long'] if e['kind'] == 'hexagram' and int(e['hex']) == h)
    yaos = sorted([int(u['yao']) for u in series['units'] if u['kind'] == 'yao' and int(u['hex']) == h and int(u['yao']) > 0]) + ([0] if f'y{h:03d}-0' in U else [])
    # 序卦传：提到本卦《名》的条目；乾坤共用首条
    short = name[-1] if name.startswith(('乾', '坤')) else None
    mine = [u for u in XU if (f'《{name[-2:] if len(name) >= 3 else name}》' in u['text'])] if not short else [XU[0]]
    if not mine: mine = [u for u in XU if name[-1] in u['text'].split('受之以')[-1:]]
    to = [u for u in XU if u['id'] > (mine[-1]['id'] if mine else 'lu-000') and '受之以' in u['text']]
    return {'hex': h, 'name': name, 'chapter': chapter_of(h), 'eye': '', 'master': None,
            'guaci': U[f'g{h:03d}']['text'], 'tuan': U[f't{h:03d}']['text'], 'daxiang': U[f'd{h:03d}']['text'],
            'xugua': {'from': mine[0]['id'] if mine else None, 'from_text': mine[0]['text'] if mine else '', 'to': to[0]['id'] if to else None, 'to_text': to[0]['text'] if to else '', 'why': ''},
            'steps': [{'yao': k, 'word': '', 'line': '', 'yao_text': U[f'y{h:03d}-{k}']['text']} for k in yaos],
            'strong': [], 'weak': [], 'structure': {}}
def check(h):
    p = plan_path(h)
    if not os.path.exists(p): return [f'{h:03d}：没有规划文件']
    d = json.load(open(p, encoding='utf-8')); bad = []
    yaos = sorted(int(u['yao']) for u in series['units'] if u['kind'] == 'yao' and int(u['hex']) == h and int(u['yao']) > 0) + ([0] if f'y{h:03d}-0' in U else [])
    for k in ('eye', 'master', 'chapter', 'steps', 'xugua'):
        if d.get(k) in (None, '', []): bad.append(f'{h:03d}：{k} 为空')
    if [s['yao'] for s in d.get('steps', [])] != yaos: bad.append(f'{h:03d}：递进步数与爻数不一致 {[s["yao"] for s in d.get("steps", [])]} vs {yaos}')
    for s in d.get('steps', []):
        if not s.get('word') or not s.get('line'): bad.append(f'{h:03d}：第 {s["yao"]} 爻的 word / line 为空')
    if d.get('master') not in yaos: bad.append(f'{h:03d}：卦主 {d.get("master")} 不是本卦的爻')
    if not d.get('xugua', {}).get('why'): bad.append(f'{h:03d}：序卦传的白话 why 为空')
    if not d.get('strong'): bad.append(f'{h:03d}：强爻为空')
    if any(k not in yaos for k in d.get('strong', []) + d.get('weak', [])): bad.append(f'{h:03d}：强弱爻里有不是本卦的爻')
    if d.get('chapter') != chapter_of(h): bad.append(f'{h:03d}：篇章 {d.get("chapter")} 应为 {chapter_of(h)}')
    return bad
cmd = sys.argv[1] if len(sys.argv) > 1 else 'check'
hs = [int(a) for a in sys.argv[2:] if a.isdigit()] or [int(e['hex']) for e in series['episodes_long'] if e['kind'] == 'hexagram']
if cmd == 'new':
    os.makedirs(PLAN, exist_ok=True)
    for h in hs:
        p = plan_path(h)
        if os.path.exists(p): print(f'{h:03d} 已有规划，跳过（要重建先删文件）'); continue
        json.dump(skeleton(h), open(p, 'w', encoding='utf-8'), ensure_ascii=False, indent=1); print(f'{h:03d} 骨架 → {p}')
elif cmd == 'check':
    bad = [b for h in hs for b in check(h)]; has = sum(1 for h in hs if os.path.exists(plan_path(h)))
    print(f'规划 {has} / {len(hs)} 卦；问题 {len(bad)} 条'); [print('  ' + b) for b in bad[:30]]
    sys.exit(1 if bad else 0)
elif cmd == 'show':
    for h in hs:
        p = plan_path(h)
        if os.path.exists(p): print(json.dumps(json.load(open(p, encoding='utf-8')), ensure_ascii=False, indent=1))
else:
    print(__doc__)
