"""
全季一致性校验 + 进度回写 + 总联系表。

把工程里所有剧本按 season/config.json 逐项比对，保证从头到尾一致；把进度回写到 season/series.json，
并生成 PROGRESS.md 进度台账。

用法（在常驻工程目录下运行）：
  python season_check.py            校验 + 回写进度
  python season_check.py --sheet 10 每 10 集再拼一张总联系表（out/_season-XX.jpg）

检查项：
  1. 剧本 id 必须在全书目录里（ep{卦序}{爻序}），且各场景的卦、爻与该集对应
  2. 节奏、旁白音色、引文音色与全季配置一致
  3. 结构一致：钩子开场、预告收尾
  4. 原则、边界两类场景必须写 basis（每句解读有依据；钩子是断语，不强制）
  5. 时长不超过配置上限
  6. **没通过交叉审的卡不写剧本**：有剧本的爻，爻卡必须是 ai-approved（独立 AI 交叉审通过）或 approved（两轮独立盲审都过）。
     config.json 的 legacy_scripts 里列的是建卡之前写的旧稿，标为「旧稿」，不算合格剧本，也不报错。
  7. 发布文案：已写的必须带字体署名；已出片却没写发布文案的给提醒

爻卡状态（写在卡片的 review.status 里）：
  unreviewed → draft（刚压出来）
  rework      → 交叉审或人工发现严重问题，退回重做
  ai-approved → 独立 AI 交叉审通过（review_cards.py apply 写入）
  approved    → 两轮独立盲审通过（review_cards.py apply --round 2 写入）；人工抽审可选，不改变放行
"""
import argparse, glob, json, os, re, subprocess, sys, datetime
HERE = os.path.dirname(os.path.abspath(__file__))
SEASON = os.path.join(HERE, '..', 'season')
KIND_CN = {'guaci': '卦辞', 'yao': '爻辞', 'tuan': '彖传', 'daxiang': '大象', 'xiaoxiang': '小象', 'wenyan': '文言',
           'xici-上': '系辞上', 'xici-下': '系辞下', 'shuogua': '说卦', 'xugua': '序卦', 'zagua': '杂卦'}
OK_CARD = ('ai-approved', 'approved')

ap = argparse.ArgumentParser()
ap.add_argument('project', nargs='?', default=os.environ.get('YJ_PROJECT') or r'D:\yijing-video')
ap.add_argument('--sheet', type=int, default=0, help='每 N 集拼一张总联系表；0 = 不拼')
args = ap.parse_args()
P = args.project
config = json.load(open(os.path.join(SEASON, 'config.json'), encoding='utf-8'))
series = json.load(open(os.path.join(SEASON, 'series.json'), encoding='utf-8'))
cast = json.load(open(os.path.join(SEASON, 'cast.json'), encoding='utf-8'))['hexagrams']
HEX_NAME = {h['num']: h['name'] for h in cast}
short = {e['id']: e for e in series['episodes_short']}
_ls = config.get('legacy_scripts', [])
LEGACY = set(_ls['ids'] if isinstance(_ls, dict) else _ls)
# 每次运行先把剧本、成片状态清零再按工程现状重算，避免已删除的剧本留下残留
for un in series['units']:
    un['status'] = {'card': un.get('status', {}).get('card', 'none'), 'script': 'none', 'video': 'none'}
EPS = re.compile(r'^ep(\d{1,2})(\d{2})$')
S = config['short']

def card_state(n, k):
    cp = os.path.join(SEASON, 'cards', f'{n:03d}-{k}.json')
    if not os.path.exists(cp): return 'none'
    st = (json.load(open(cp, encoding='utf-8')).get('review') or {}).get('status', 'unreviewed')
    return {'unreviewed': 'draft'}.get(st, st)

problems, notes, rows = [], [], []
STRUCT = {}          # 每集的结构型，循环后查多样性
script_ids = set()
for f in sorted(glob.glob(os.path.join(P, 'content', '*.json'))):
    name = os.path.splitext(os.path.basename(f))[0]
    if name.startswith('_') or name == 'demo': continue
    ep = json.load(open(f, encoding='utf-8'))
    eid = ep.get('id', name)
    m = EPS.match(eid)
    if not m or not 1 <= int(m.group(1)) <= 64:
        notes.append(f'{name}：不是逐爻集（id {eid}），不比对短视频线')
        continue
    if eid not in short:
        problems.append(f'{eid}：不在全书目录里'); continue
    u = short[eid]; hx, y = u['hex'], u['yao']
    script_ids.add(eid)
    out = []
    if ep.get('pace') != S['pace']: out.append(f'节奏 {ep.get("pace")} ≠ 全季 {S["pace"]}')
    if ep.get('pace') == 'douyin' and ep.get('structure') not in ('misread', 'debate', 'failure') and eid not in LEGACY:
        out.append('顶层缺 structure 或值不合法（misread / debate / failure）')
    # 全书感：该卦的规划必须存在且过校验，剧本才知道自己在篇里的位置
    plan_p = os.path.join(SEASON, 'plan', f'{hx:03d}.json')
    if eid not in LEGACY and not os.path.exists(plan_p): out.append(f'没有卦级规划 season/plan/{hx:03d}.json（python tools/plan_hex.py new {hx} 后填 eye / steps）')
    STRUCT[eid] = ep.get('structure')
    if ep.get('voice') and ep['voice'] != S['voice']: out.append(f'旁白 {ep["voice"]} ≠ 全季 {S["voice"]}')
    for i, s in enumerate(ep['scenes'], 1):
        if s.get('voiceName') and s['voiceName'] != S['quoteVoice']:
            out.append(f'第{i}场 引文音色 {s["voiceName"]} ≠ 全季 {S["quoteVoice"]}')
        if s.get('hexagram') is not None and s.get('yao') is not None and s['hexagram'] != hx:
            out.append(f'第{i}场 卦 {s["hexagram"]} ≠ 本集的卦 {hx}')
        if s.get('yao') is not None and s['yao'] != y and s['type'] != 'outro':
            out.append(f'第{i}场 爻 {s["yao"]} ≠ 本集的爻 {y}')
        if s['type'] in ('principle', 'boundary') and not s.get('basis'):
            out.append(f'第{i}场 {s["type"]} 没有 basis（每句解读要有依据）')
        if s['type'] == 'hook' and i != 1: out.append(f'第{i}场 钩子应放在第 1 场')
        if s['type'] == 'outro' and i != len(ep['scenes']): out.append(f'第{i}场 预告应收尾')
    if ep['scenes'][0]['type'] != 'hook': out.append('第1场不是钩子开场')
    if ep['scenes'][-1]['type'] != 'outro': out.append('最后一场不是预告收尾')
    epj = os.path.join(P, 'src', 'data', 'episodes', f'{name}.json')
    secs = None
    if os.path.exists(epj):
        d = json.load(open(epj, encoding='utf-8')); secs = sum(s['frames'] for s in d['scenes']) / d.get('fps', 30)
        if secs > S['maxSeconds']: out.append(f'时长 {secs:.0f}s 超过上限 {S["maxSeconds"]}s')
    pubs = glob.glob(os.path.join(P, 'publish', f'{eid}*.txt'))
    for pub in pubs:
        if config['attribution'] not in open(pub, encoding='utf-8').read():
            out.append(f'发布文案 {os.path.basename(pub)} 缺字体署名')
    vid = os.path.join(P, 'out', f'{eid}.mp4'); has_video = os.path.exists(vid)
    if has_video and not pubs: notes.append(f'{eid}：已出片但没有发布文案（python tools/make_publish.py {eid}）')
    cs = card_state(hx, y)
    if eid in LEGACY:
        st = 'legacy'
        if cs in OK_CARD: notes.append(f'{eid}：旧稿，但爻卡已通过，可用卡片重写后从 legacy_scripts 里移除')
    else:
        st = 'script'
        if cs not in OK_CARD: out.append(f'爻卡状态是「{cs}」，没通过交叉审不能写剧本')
    problems += [f'{eid}（{HEX_NAME.get(hx, "")}·{u["name"]}）：{o}' for o in out]
    rows.append((eid, f'{HEX_NAME.get(hx, "")}·{u["name"]}', cs, st, has_video, secs, bool(pubs)))
    for uid in u['units']:
        for un in series['units']:
            if un['id'] == uid: un['status'] = {'card': cs, 'script': st, 'video': 'video' if has_video else 'none'}

# —— 结构多样性：合格剧本按集序，连续三集不得同一型；分歧型不得超过一半 ——
order = sorted(e for e in STRUCT if e in script_ids and e not in LEGACY)
for a, b, c in zip(order, order[1:], order[2:]):
    if STRUCT[a] and STRUCT[a] == STRUCT[b] == STRUCT[c]:
        problems.append(f'结构单一：{a}、{b}、{c} 连续三集都是 {STRUCT[a]}，换一种（misread / debate / failure）')
val = [STRUCT[e] for e in order if STRUCT[e]]
if val and val.count('debate') > len(val) / 2:
    problems.append(f'分歧型 {val.count("debate")}/{len(val)} 超过一半，分歧不够硬的爻改回反误读型')
struct_cnt = {k: val.count(k) for k in ('misread', 'debate', 'failure')}

# —— callback 链：每集预告（overlay.nextLabel）指向的下一爻，必须是目录里的下一集 ——
# 标签形如「下一爻 · 乾 九二 · 第二步 見」「下一卦 · 蒙 初六 · …」「下一篇 · 第二篇 争与合 · …」；
# 卦末（上九 / 上六）乾、坤预告用九 / 用六，其余卦末预告下一卦初爻；篇末预告下一篇
CH_END = {4: '需', 10: '訟', 16: '謙', 24: '隨', 30: '咸', 36: '損', 40: '蹇', 46: '困', 52: '漸', 58: '渙'}   # 篇末卦 → 下一篇首卦
cast_by = {h['num']: h for h in cast}
def yao_name(k, hx):
    lines = cast_by[hx]['lines']; yang = lines[k - 1] == '1'; POS = ['初', '二', '三', '四', '五', '上']
    return (POS[k - 1] + ('九' if yang else '六')) if k in (1, 6) else (('九' if yang else '六') + POS[k - 1])
def expected_next(hx, y):
    if y == 6:
        if hx in (1, 2): return (hx, 0)                    # 乾、坤卦末预告用九 / 用六
        return (hx + 1, 1)
    return (hx, y + 1)
for f in sorted(glob.glob(os.path.join(P, 'content', 'ep*.json'))):
    name = os.path.splitext(os.path.basename(f))[0]
    ep = json.load(open(f, encoding='utf-8')); eid = ep.get('id', name); m = EPS.match(eid)
    if not m or eid in LEGACY: continue
    hx, y = int(m.group(1)), int(m.group(2))
    out_scene = ep['scenes'][-1]; label = ((out_scene.get('overlay') or {}).get('nextLabel') or '')
    if not label: continue
    exp_h, exp_y = expected_next(hx, y)
    exp_name = '用九' if (exp_h == 1 and exp_y == 0) else '用六' if (exp_h == 2 and exp_y == 0) else HEX_NAME.get(exp_h, '')
    if hx in CH_END and y == 6:
        ok = label.startswith('下一篇')
    elif exp_y is None:
        ok = exp_name in label
    elif exp_y == 0:
        ok = exp_name in label
    else:
        ok = (exp_name in label) and (yao_name(exp_y, exp_h) in label)
    if not ok: problems.append(f'{eid}：预告「{label}」与目录的下一集不符，应为 {exp_name} {yao_name(exp_y, exp_h) if exp_y else ""}')

# —— 跨集重复（只提醒）：钩子套同一句式、同一人物在同一篇里栽两次 ——
hooks = {}; persons = {}
for f in sorted(glob.glob(os.path.join(P, 'content', 'ep*.json'))):
    ep = json.load(open(f, encoding='utf-8')); eid = ep.get('id', '')
    if eid not in script_ids or eid in LEGACY: continue
    h = ep['scenes'][0].get('voice', '')
    hooks.setdefault(re.sub(r'[，。？：「」、；]', '', h)[-6:], []).append(eid)          # 钩子去掉标点后的句尾 6 字
    for who in {s.get('person') for s in ep['scenes'] if s.get('type') == 'story' and s.get('person')}:
        persons.setdefault(who, []).append(eid)
for k, v in hooks.items():
    if len(v) > 1: notes.append(f'钩子句式重复「…{k}」：{"、".join(v)}，换一种开场')
for who, v in persons.items():
    if len(v) > 1: notes.append(f'史例人物重复「{who}」：{"、".join(v)}，同一人物别在一篇里用两次')

# —— 汇总 ——
cards = glob.glob(os.path.join(SEASON, 'cards', '*.json'))
def cst(f): return (json.load(open(f, encoding='utf-8')).get('review') or {}).get('status', 'unreviewed')
cnt = {'draft': 0, 'rework': 0, 'ai-approved': 0, 'approved': 0}
for f in cards: cnt[cst(f)] = cnt.get(cst(f), 0) + 1
by = {}
for un in series['units']:
    k = KIND_CN.get(un['kind'], un['kind']); by.setdefault(k, {'总': 0, '卡': 0, '剧本': 0, '旧稿': 0, '成片': 0})
    by[k]['总'] += 1
    if un['status']['card'] in OK_CARD: by[k]['卡'] += 1
    if un['status']['script'] == 'script': by[k]['剧本'] += 1
    if un['status']['script'] == 'legacy': by[k]['旧稿'] += 1
    if un['status']['video'] != 'none': by[k]['成片'] += 1
series['progress'] = {'updated': datetime.date.today().isoformat(), 'cards': {'total': len(cards), **cnt}, 'scripts_ok': sum(1 for r in rows if r[3] == 'script'),
                      'scripts_legacy': sum(1 for r in rows if r[3] == 'legacy'), 'videos': sum(1 for r in rows if r[4]), 'by_kind': by}
series['rules']['status'] = 'card: none / draft 已建卡未审 / rework 退回重做 / ai-approved 交叉审通过 / approved 两轮独立盲审通过；script: legacy 建卡前旧稿 / script；video: video'
json.dump(series, open(os.path.join(SEASON, 'series.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)

L = ['# 全书视频 · 进度台账', '', f'更新：{series["progress"]["updated"]}，由 `tools/season_check.py` 自动回写。全季配置见 `season/config.json`。', '',
     '## 总览', '', '| 类别 | 单元数 | 爻卡已通过 | 合格剧本 | 旧稿 | 成片 |', '|---|---|---|---|---|---|']
for k, v in by.items(): L.append(f'| {k} | {v["总"]} | {v["卡"]} | {v["剧本"]} | {v["旧稿"]} | {v["成片"]} |')
pr = series['progress']
L += ['', f"爻卡 {pr['cards']['total']} / 386 张：草稿 {cnt['draft']}、退回 {cnt['rework']}、第一轮通过 {cnt['ai-approved']}、双盲审通过 {cnt['approved']}。",
      f"短视频：合格剧本 {pr['scripts_ok']} 集，旧稿 {pr['scripts_legacy']} 集（建卡前所写，待用卡片重写），已出片 {pr['videos']} / {len(series['episodes_short'])} 集。", '',
      '## 逐集', '', '| 集 | 卦 · 爻 | 爻卡 | 剧本 | 成片 | 时长 | 发布文案 |', '|---|---|---|---|---|---|---|']
for eid, nm, cs, st, hv, secs, pub in rows:
    L.append(f'| {eid} | {nm} | {cs} | {"旧稿" if st == "legacy" else st} | {"已出" if hv else "—"} | {f"{secs:.0f}s" if secs else "—"} | {"已写" if pub else "—"} |')
open(os.path.join(SEASON, 'PROGRESS.md'), 'w', encoding='utf-8').write('\n'.join(L) + '\n')

# —— 总联系表 ——
if args.sheet:
    sheets = sorted(glob.glob(os.path.join(P, 'out', 'ep*.sheet.jpg')))
    for n in range(0, len(sheets), args.sheet):
        grp = sheets[n:n + args.sheet]
        if len(grp) < 2: continue
        outp = os.path.join(P, 'out', f'_season-{n // args.sheet + 1:02d}.jpg')
        inputs = sum([['-i', g] for g in grp], [])
        cols = min(5, len(grp))
        lay = ''.join(f'[{i}:v]scale=432:384[v{i}];' for i in range(len(grp))) + ''.join(f'[v{i}]' for i in range(len(grp))) + f'xstack=inputs={len(grp)}:layout=' + '|'.join(f'{(i % cols) * 432}_{(i // cols) * 384}' for i in range(len(grp)))
        subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', *inputs, '-filter_complex', lay, '-q:v', '3', outp], check=False)
        notes.append(f'总联系表 {outp}（{len(grp)} 集）')

for x in notes: print('NOTE ', x)
for x in problems: print('FAIL ', x)
print(f'\n检查 {len(rows)} 条逐爻集：{"全部一致" if not problems else f"{len(problems)} 处不一致"}')
print(f"进度：爻卡 {pr['cards']['total']}/386（第一轮 {cnt['ai-approved']}，双盲审 {cnt['approved']}）；合格剧本 {pr['scripts_ok']}，旧稿 {pr['scripts_legacy']}；已出片 {pr['videos']}；台账已写 season/PROGRESS.md")
sys.exit(1 if problems else 0)
