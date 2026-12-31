"""
精讲线（B 线）剧本骨架：一卦一集，慢节奏 6–12 分钟。

  python script_long.py 1            为乾卦生成 L001.json（已存在则跳过；--force 覆盖）
  python script_long.py 3 --force    覆盖

前置：该卦的卦级规划 season/plan/HHH.json 与爻卡都已通过。
骨架结构（37 场左右）：
  片头八卦盘 → 上下卦 → 错综 → 六位 → 应 → 卦辞 → 彖传 → 大象
  → 每爻：爻辞（引文声部）→ 多家注疏并列（条目逐字取爻卡 readings）→ 处境（取卡片 modern_gist）
  → 用九 / 用六 → 文言（乾坤有）→ 收束 → 爻变到下一卦
讲解句：注疏场用规划的六步 line，处境场用卡片 modern_gist，都是忠于卡片的占位，写手按 references/content-guide.md 润色；
每场口播 ≤ 40 字。写完 `python scripts/validate.py content/L00N.json`，再 `make_episode.py L00N` 出片。
"""
import json, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.normpath(os.path.join(HERE, '..'))
SEASON = os.path.join(ROOT, 'season'); P = os.path.join(ROOT, '..', '..', '..', '..', 'yijing-video') if False else r'D:\yijing-video'
argv = sys.argv[1:]; force = '--force' in argv; hs = [int(a) for a in argv if a.isdigit()]
if not hs: print(__doc__); sys.exit(1)
series = json.load(open(os.path.join(SEASON, 'series.json'), encoding='utf-8')); U = {u['id']: u for u in series['units']}
cast = {h['num']: h for h in json.load(open(os.path.join(SEASON, 'cast.json'), encoding='utf-8'))['hexagrams']}
Y = 'zh-CN-YunyangNeural'
D = '零一二三四五六七八九'
def CN(n): return D[n] if n < 10 else ('十' if n < 20 else D[n // 10] + '十') + (D[n % 10] if n % 10 else '')
def cut(v, n=40):
    out = ''
    for p in re.split(r'(?<=[。；])', v):
        if len(out) + len(p) > n: break
        out += p
    return (out or v[:n]).rstrip('，；')
def clip(q, n=24):
    out = ''
    for p in re.split(r'(?<=[，。；：])', q):
        if len(out) + len(p) > n: break
        out += p
    return (out or q[:n]).strip('，。；：')
def card(h, k):
    p = os.path.join(SEASON, 'cards', f'{h:03d}-{k}.json'); return json.load(open(p, encoding='utf-8')) if os.path.exists(p) else None
def items(c, n=3):
    return [{'name': r['author'].split('（')[0], 'text': clip(r['quote'])} for r in c['readings']][:n] if c else []
ov = lambda title, **k: {'title': title, **k}
def build(h):
    pl = json.load(open(os.path.join(SEASON, 'plan', f'{h:03d}.json'), encoding='utf-8'))
    name = cast[h]['name']; title = cast[h]['title']; tri = cast[h]
    SC = []
    def add(t, voice=None, **kw):
        voice = cut(voice) if voice else None
        sc = {'type': t, 'min': round(len(voice) / 5 + 2.5, 1) if voice else kw.pop('min', 5)}; sc.update(kw)
        if voice: sc['voice'] = voice
        if t == 'principle' and not sc.get('basis'): sc['basis'] = '出自爻卡 modern_gist'
        SC.append(sc)
    nex = h % 64 + 1
    add('wheel', f'《周易》第{CN(h)}卦，{name}。', min=6, overlay=ov(name, vertical=True, subtitle=title, stamp=True, kicker=f'第{CN(h)}卦'))
    add('trigrams', f'{tri["lower"]["trigram"]}下{tri["upper"]["trigram"]}上，{title}。{cut(pl["eye"], 24)}', hexagram=h, overlay=ov(f'{tri["lower"]["trigram"]}下{tri["upper"]["trigram"]}上'))
    add('cuozong', f'六爻全变是{cast[tri["cuo"]]["name"]}；倒过来是{cast[tri["zong"]]["name"]}。', hexagram=h, overlay=ov(f'錯卦{cast[tri["cuo"]]["name"]} · 綜卦{cast[tri["zong"]]["name"]}'))
    add('ruler', '六个位置：初、二、三、四、五、上。二和五是中位，阳爻在奇数位、阴爻在偶数位叫当位。', hexagram=h, overlay=ov('六位'))
    add('relations', '初与四、二与五、三与上两两相看，一阴一阳叫有应。', hexagram=h, overlay=ov('應'))
    add('hexagram', U[f'g{h:03d}']['text'], hexagram=h, min=6, voiceName=Y, overlay=ov('卦辭', titleSize=120))
    add('text', f'卦辞「{U[f"g{h:03d}"]["text"]}」{pl["xugua"]["why"]}。', overlay=ov('卦辭怎麼讀', note=(pl['xugua'].get('to_text') or '')[:30]))
    add('hexagram', U[f't{h:03d}']['text'][:40], hexagram=h, min=6, voiceName=Y, overlay=ov('彖傳', titleSize=110))
    add('text', f'彖传解释卦名和卦辞。这一卦是：{pl["eye"]}', overlay=ov('彖傳'))
    add('hexagram', U[f'd{h:03d}']['text'], hexagram=h, min=6, voiceName=Y, overlay=ov('大象', titleSize=110))
    add('text', '大象从卦象推出君子该怎么做。', overlay=ov('大象'))
    for st in pl['steps']:
        k = st['yao']; c = card(h, k); yn = U[f'y{h:03d}-{k}'].get('name') or st['word']; o = ov(yn, titleSize=120)
        add('hexagram', U[f'y{h:03d}-{k}']['text'], hexagram=h, yao=k, min=6, voiceName=Y, overlay=ov(yn, titleSize=120))
        add('commentary', st['line'], hexagram=h, yao=k, items=items(c), overlay=o)
        if c and c.get('modern_gist'): add('principle', c['modern_gist'], hexagram=h, yao=k, overlay=o)
    for u in [u for u in series['units'] if u['kind'] == 'wenyan' and int(u['hex']) == h][:2]:
        add('hexagram', u['text'][:40], hexagram=h, min=7, voiceName=Y, overlay=ov('文言傳', titleSize=110))
    add('text', '六步走完。' + pl['xugua']['why'], overlay=ov(f'{name}之後是{cast[nex]["name"]}'))
    add('morph', f'下一卦：{cast[nex]["name"]}。', **{'from': h, 'to': nex},
        overlay=dict(nextLabel=f'下一卦 · {cast[nex]["name"]} · 精講', nextText=cast[nex]['title']))
    # 六步进度轨：字用数据表的繁体爻题末字不够准，先用规划的 word（写手改成繁体），label 留空由写手填人物处境
    steps = [{'yao': st['yao'], 'word': st.get('word', ''), 'label': st.get('label', '')} for st in pl['steps'] if st['yao'] > 0]
    return {'id': f'L{h:03d}', 'kind': 'long', 'title': f'{name}卦精讲', 'pace': 'classic', 'steps': steps, 'scenes': SC}
for h in hs:
    out = os.path.join(P, 'content', f'L{h:03d}.json')
    if os.path.exists(out) and not force: print(f'L{h:03d} 已存在，跳过（--force 覆盖）'); continue
    ep = build(h); json.dump(ep, open(out, 'w', encoding='utf-8'), ensure_ascii=False, indent=2)
    print(f'L{h:03d} → {out}：{len(ep["scenes"])} 场，最短 {sum(s["min"] for s in ep["scenes"]):.0f} 秒；口播最长 {max(len(s.get("voice","")) for s in ep["scenes"])} 字。下一步：按 content-guide 润色讲解句，validate 后 make_episode')
