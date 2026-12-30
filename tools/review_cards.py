"""
爻卡交叉审调度：机器验收 → 独立 AI 盲审（两轮，角色不同）→ 回写状态。人工抽审可选，不是放行条件。

  python review_cards.py status                 各卡状态一览
  python review_cards.py plan [卡号…]           第一轮：unreviewed 且通过机器验收的卡，生成盲审提示词（_review/prompt.md）
  python review_cards.py apply [文件]           读第一轮结果：pass → ai-approved；rework → rework 并挂上问题
  python review_cards.py plan --round 2         第二轮：ai-approved 的卡，生成考据员提示词（_review/prompt-r2.md）
  python review_cards.py apply --round 2 [文件] 读第二轮结果：pass → approved（双盲审通过）；rework → rework
  python review_cards.py rework <卡号>          为退回的卡生成重做提示词（_review/rework-<卡号>.md）
  python review_cards.py approve <卡号> [备注]  （可选）人工抽审，只记一笔；不是放行条件

状态流转：unreviewed →(第一轮 pass)→ ai-approved →(第二轮 pass)→ approved（两轮独立盲审都过，才算放行）
                   ↘(任一轮 rework)→ rework → 重做完改回 unreviewed，再从第一轮重走
重做时把卡片 review.status 改回 unreviewed，并把 review.ai_issues / ai2_issues 清空。
两轮必须由不同的子代理执行，第二轮的提示词明令不许读第一轮结果。
"""
import datetime, json, os, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, '..'))
CARDS = os.path.join(ROOT, 'season', 'cards'); REV = os.path.join(CARDS, '_review')
def st(f): return (json.load(open(f, encoding='utf-8')).get('review') or {}).get('status', 'unreviewed')
def card_path(cid): return os.path.join(CARDS, cid + '.json')
def all_cards(): return sorted(f[:-5] for f in os.listdir(CARDS) if f.endswith('.json') and not f.startswith('_'))

argv = sys.argv[1:]
cmd = argv[0] if argv else 'status'
round2 = '--round' in argv and '2' in argv
positional = [a for a in argv[1:] if not a.startswith('--') and a != '2']
def bad_cards():
    r = subprocess.run([sys.executable, os.path.join(HERE, 'verify_cards.py')], capture_output=True, text=True, encoding='utf-8')
    return [l.split()[1] for l in r.stdout.splitlines() if l.startswith('✗') or l.startswith('FAIL')]

if cmd == 'status':
    for cid in all_cards():
        c = json.load(open(card_path(cid), encoding='utf-8')); rv = c.get('review') or {}
        extra = f' 双盲审通过' if (rv.get('rounds') == 2 and rv.get('status') == 'approved') else ''
        if rv.get('ai_issues') or rv.get('ai2_issues'): extra += f' 记了 {len(rv.get("ai_issues") or []) + len(rv.get("ai2_issues") or [])} 条'
        if rv.get('human_checked_at'): extra += ' 人工看过'
        print(f'{cid} {c.get("hex_name", "")}·{c.get("yao_name", ""):<3} {st(card_path(cid)):<12}{extra}')
elif cmd == 'plan':
    bad = bad_cards()
    ids = positional or [c for c in all_cards() if st(card_path(c)) == ('ai-approved' if round2 else 'unreviewed')]
    ids = [c for c in ids if c not in bad]
    if not ids: print('没有待审的卡（都审过了，或都没通过机器验收）'); sys.exit(0)
    tpl = open(os.path.join(ROOT, 'references', 'card-review-prompt-2.md' if round2 else 'card-review-prompt.md'), encoding='utf-8').read()
    prompt = tpl.replace('{SKILL_DIR}', ROOT).replace('{N}', str(len(ids))).replace('{CARD_LIST}', '、'.join(f'`{c}.json`' for c in ids))
    os.makedirs(REV, exist_ok=True); p = os.path.join(REV, 'prompt-r2.md' if round2 else 'prompt.md'); open(p, 'w', encoding='utf-8').write(prompt)
    print(f'{"第二轮" if round2 else "第一轮"}待盲审 {len(ids)} 张（已跳过未通过机器验收的 {len(bad)} 张）：{" ".join(ids)}')
    print(f'提示词已写入 {p}\n下一步：用 subagent 工具派一个没参与写卡、也没审过这一轮的子代理，把该文件全文作为它的任务；它完成后运行 apply' + (' --round 2' if round2 else '') + '。')
elif cmd == 'apply':
    src = positional[0] if positional else os.path.join(REV, 'ai-review-2.json' if round2 else 'ai-review.json')
    rep = json.load(open(src, encoding='utf-8')); n_pass = n_rework = 0
    for cid, v in rep.items():
        if cid.startswith('_') or not os.path.exists(card_path(cid)): continue
        c = json.load(open(card_path(cid), encoding='utf-8')); c.setdefault('review', {})
        rv = c['review']
        rv['ai2_issues' if round2 else 'ai_issues'] = v.get('issues', [])
        rv['ai2_reviewed_at' if round2 else 'ai_reviewed_at'] = datetime.date.today().isoformat()
        if v.get('verdict') == 'rework':
            rv['status'] = 'rework'; rv['rework_round'] = 2 if round2 else 1; rv.pop('rounds', None); n_rework += 1
        elif round2:
            rv['status'] = 'approved'; rv['rounds'] = 2; n_pass += 1          # 两轮独立盲审都过
        else:
            rv['status'] = 'ai-approved'; n_pass += 1
        json.dump(c, open(card_path(cid), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(f'已回写第{"二" if round2 else "一"}轮：通过 {n_pass} 张（{"approved，双盲审通过" if round2 else "ai-approved"}），退回 {n_rework} 张（rework）')
    subprocess.run([sys.executable, os.path.join(HERE, 'verify_cards.py')])
elif cmd == 'rework':
    cid = positional[0]; c = json.load(open(card_path(cid), encoding='utf-8')); rv = c.get('review') or {}
    iss = (rv.get('ai2_issues') if rv.get('rework_round') == 2 else rv.get('ai_issues')) or []
    lines = [f'# 返工：{cid} {c.get("hex_name", "")}·{c.get("yao_name", "")}（第 {rv.get("rework_round", 1)} 轮盲审退回）', '',
             '你的这张卡在独立盲审中被退回。按下面的问题逐条改，改完把 `review.status` 改回 `unreviewed`、清空 `review.ai_issues` 和 `review.ai2_issues`，',
             f'然后运行 `python {os.path.join(HERE, "verify_cards.py")}` 确认不报 FAIL，再从第一轮重走 plan → apply。', '',
             '规矩不变：引文逐字来自材料包 `_raw\\' + cid + '.json`；《周易正义》的读法 author 只能写「王弼」或「孔颖达」（材料包里以〔王弼注〕〔孔颖达疏〕为界）；不改 `jing`、`position`。', '']
    for i, x in enumerate(iss, 1):
        lines.append(f"{i}. [{x.get('severity', '')}] `{x.get('field', '')}`：{x.get('problem', '')}\n   证据：{x.get('evidence', '')}")
    os.makedirs(REV, exist_ok=True); p = os.path.join(REV, f'rework-{cid}.md'); open(p, 'w', encoding='utf-8').write('\n'.join(lines) + '\n')
    print(f'返工提示词已写入 {p}')
elif cmd == 'approve':
    cid = positional[0]; note = ' '.join(positional[1:])
    c = json.load(open(card_path(cid), encoding='utf-8')); c.setdefault('review', {})
    c['review']['human_checked_at'] = datetime.date.today().isoformat()
    if note: c['review']['notes'] = note
    if c['review'].get('status') == 'ai-approved': c['review']['status'] = 'approved'      # 人工看过也算放行，但不是必须
    json.dump(c, open(card_path(cid), 'w', encoding='utf-8'), ensure_ascii=False, indent=1); print(f'{cid} 已记录人工抽审（可选环节）')
else:
    print(__doc__)
