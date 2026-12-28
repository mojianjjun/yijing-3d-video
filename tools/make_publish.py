"""
发布文案生成器：按集生成标题、简介、话题，末尾带崇羲篆体署名。season_check.py 会检查署名。

用法（在常驻工程目录下）：
  python <技能>/tools/make_publish.py ep101 ep102        生成到 publish/<id>.txt（已存在则覆盖）
  python <技能>/tools/make_publish.py --all               给所有已出片的逐爻集生成

文案从哪来：
  标题   钩子场景的口播（简体，抖音标题用简体），前缀「卦名·爻题」，超过 30 字截断
  简介   爻辞（繁体，取自数据表）+ 各原则场景的口播 + 出处（basis）
  话题   固定话题 + 卦名
  署名   config.json 的 attribution（字体授权要求，不可删）
"""
import datetime, json, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, '..'))
SEASON = os.path.join(ROOT, 'season')
P = os.getcwd()
config = json.load(open(os.path.join(SEASON, 'config.json'), encoding='utf-8'))
series = json.load(open(os.path.join(SEASON, 'series.json'), encoding='utf-8'))
U = {u['id']: u for u in series['units']}
short = {e['id']: e for e in series['episodes_short']}

def make(eid):
    src = os.path.join(P, 'content', f'{eid}.json')
    if not os.path.exists(src): return None, f'{eid}：没有剧本 content/{eid}.json'
    ep = json.load(open(src, encoding='utf-8')); e = short.get(eid)
    if not e: return None, f'{eid}：不在全书目录里'
    hx, k = e['hex'], e['yao']; u = U.get(f'y{hx:03d}-{k}')
    card_p = os.path.join(SEASON, 'cards', f'{hx:03d}-{k}.json')
    hx_name = (json.load(open(card_p, encoding='utf-8')).get('hex_name') if os.path.exists(card_p) else None) or next(h['name'] for h in json.load(open(os.path.join(SEASON, 'cast.json'), encoding='utf-8'))['hexagrams'] if h['num'] == hx)
    hook = ep['scenes'][0]; principles = [s for s in ep['scenes'] if s['type'] == 'principle']; boundary = next((s for s in ep['scenes'] if s['type'] == 'boundary'), None)
    title = f"{hx_name}·{u['name']}：{hook.get('voice', '').rstrip('。！')}"
    if len(title) > 30: title = title[:29] + '…'
    bases = []
    for s in principles + ([boundary] if boundary else []):
        b = s.get('basis')
        # basis 是给人审看的依据，夹着「现代职场类比，非经文」这类内部备注；只有真正的引文才进简介
        if b and b.startswith('《') and not re.search(r'类比|发挥|非经文|引申|个人', b) and b not in bases: bases.append(b)
    xx = U.get(f'x{hx:03d}-{k}')
    lines = [f'【标题】{title}', '', '【简介】',
             f"{hx_name}·{u['name']}「{u['text']}」"]
    if xx: lines.append(f"《象》曰：{xx['text']}")
    lines.append('')
    for s in principles + ([boundary] if boundary else []):
        if s.get('voice'): lines.append(s['voice'])
    if bases: lines += ['', '出处：' + '；'.join(bases)]
    lines += ['', config['attribution'], '', f"【话题】#易经 #周易 #{hx_name}卦 #国学 #传统文化 #职场"]
    out = os.path.join(P, 'publish', f'{eid}.txt'); os.makedirs(os.path.dirname(out), exist_ok=True)
    open(out, 'w', encoding='utf-8').write('\n'.join(lines) + '\n')
    return out, f'{eid}：{title}'

args = sys.argv[1:]
if args == ['--all']:
    args = sorted(os.path.basename(f)[:-4] for f in os.listdir(os.path.join(P, 'out')) if re.fullmatch(r'ep\d+\.mp4', f) and os.path.exists(os.path.join(P, 'content', f[:-4] + '.json')))
if not args: print(__doc__); sys.exit(1)
for eid in args:
    out, msg = make(eid); print(('已生成 ' if out else '跳过 ') + msg + (f' → publish/{eid}.txt' if out else ''))
