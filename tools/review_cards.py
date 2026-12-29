"""
爻卡交叉审调度：机器验收 → 独立 AI 交叉审 → 回写状态 → 人工抽审。

  python review_cards.py status              各卡状态一览
  python review_cards.py plan [卡号…]        列出待审且已通过机器验收的卡，生成盲审提示词（_review/prompt.md）
  python review_cards.py apply [文件]        读盲审结果（默认 _review/ai-review.json）回写：pass → ai-approved；rework → rework 并挂上问题
  python review_cards.py rework <卡号>       为退回的卡生成重做提示词（_review/rework-<卡号>.md），交回原写卡人或新子代理
  python review_cards.py approve <卡号> [备注]  人工抽审通过 → approved

状态流转：unreviewed →(apply pass)→ ai-approved →(approve)→ approved
                    ↘(apply rework)→ rework → 重做完改回 unreviewed 再 plan
重做时把卡片 review.status 改回 unreviewed，并把 review.ai_issues 清空；重做稿重走 plan → apply。
"""
import datetime, json, os, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, '..'))
CARDS = os.path.join(ROOT, 'season', 'cards'); REV = os.path.join(CARDS, '_review')
def st(f): return (json.load(open(f, encoding='utf-8')).get('review') or {}).get('status', 'unreviewed')
def card_path(cid): return os.path.join(CARDS, cid + '.json')
def all_cards(): return sorted(f[:-5] for f in os.listdir(CARDS) if f.endswith('.json') and not f.startswith('_'))

cmd = sys.argv[1] if len(sys.argv) > 1 else 'status'
if cmd == 'status':
    for cid in all_cards():
        c = json.load(open(card_path(cid), encoding='utf-8'))
        iss = len((c.get('review') or {}).get('ai_issues') or [])
        print(f'{cid} {c.get("hex_name", "")}·{c.get("yao_name", ""):<3} {st(card_path(cid)):<12}' + (f' 交叉审记了 {iss} 条' if iss else ''))
elif cmd == 'plan':
    ids = sys.argv[2:] or [c for c in all_cards() if st(card_path(c)) == 'unreviewed']
    r = subprocess.run([sys.executable, os.path.join(HERE, 'verify_cards.py')], capture_output=True, text=True, encoding='utf-8')
    bad = [l.split()[1] for l in r.stdout.splitlines() if l.startswith('✗')]
    ids = [c for c in ids if c not in bad]
    if not ids: print('没有待审的卡（都审过了，或都没通过机器验收）'); sys.exit(0)
    tpl = open(os.path.join(ROOT, 'references', 'card-review-prompt.md'), encoding='utf-8').read()
    tpl = tpl.replace('{SKILL_DIR}', ROOT)
    prompt = tpl.replace('{N}', str(len(ids))).replace('{CARD_LIST}', '、'.join(f'`{c}.json`' for c in ids))
    os.makedirs(REV, exist_ok=True); p = os.path.join(REV, 'prompt.md'); open(p, 'w', encoding='utf-8').write(prompt)
    print(f'待盲审 {len(ids)} 张（已跳过未通过机器验收的 {len(bad)} 张）：{" ".join(ids)}')
    print(f'提示词已写入 {p}\n下一步：用 subagent 工具派一个子代理，把该文件全文作为它的任务；它完成后运行 apply。')
elif cmd == 'apply':
    src = sys.argv[2] if len(sys.argv) > 2 else os.path.join(REV, 'ai-review.json')
    rep = json.load(open(src, encoding='utf-8')); n_pass = n_rework = 0
    for cid, v in rep.items():
        if cid.startswith('_') or not os.path.exists(card_path(cid)): continue
        c = json.load(open(card_path(cid), encoding='utf-8'))
        c.setdefault('review', {})
        c['review']['ai_issues'] = v.get('issues', []); c['review']['ai_reviewed_at'] = datetime.date.today().isoformat()
        if v.get('verdict') == 'rework':
            c['review']['status'] = 'rework'; n_rework += 1
        else:
            c['review']['status'] = 'ai-approved'; n_pass += 1
        json.dump(c, open(card_path(cid), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(f'已回写：交叉审通过 {n_pass} 张（ai-approved），退回 {n_rework} 张（rework）')
    subprocess.run([sys.executable, os.path.join(HERE, 'verify_cards.py')])
elif cmd == 'rework':
    cid = sys.argv[2]; c = json.load(open(card_path(cid), encoding='utf-8'))
    iss = (c.get('review') or {}).get('ai_issues') or []
    lines = [f'# 返工：{cid} {c.get("hex_name", "")}·{c.get("yao_name", "")}', '',
             '你的这张卡在独立交叉审中被退回。按下面的问题逐条改，改完把 `review.status` 改回 `unreviewed`、清空 `review.ai_issues`，',
             f'然后运行 `python {os.path.join(HERE, "verify_cards.py")}` 确认不报 FAIL。', '',
             '规矩不变：引文逐字来自材料包 `_raw\\' + cid + '.json`；《周易正义》的读法 author 只能写「王弼」或「孔颖达」（材料包里以〔王弼注〕〔孔颖达疏〕为界）；不改 `jing`、`position`。', '']
    for i, x in enumerate(iss, 1):
        lines.append(f"{i}. [{x.get('severity', '')}] `{x.get('field', '')}`：{x.get('problem', '')}\n   证据：{x.get('evidence', '')}")
    os.makedirs(REV, exist_ok=True); p = os.path.join(REV, f'rework-{cid}.md'); open(p, 'w', encoding='utf-8').write('\n'.join(lines) + '\n')
    print(f'返工提示词已写入 {p}')
elif cmd == 'approve':
    cid = sys.argv[2]; note = ' '.join(sys.argv[3:])
    c = json.load(open(card_path(cid), encoding='utf-8')); c.setdefault('review', {})
    c['review']['status'] = 'approved'; c['review']['human_checked_at'] = datetime.date.today().isoformat()
    if note: c['review']['notes'] = note
    json.dump(c, open(card_path(cid), 'w', encoding='utf-8'), ensure_ascii=False, indent=1); print(f'{cid} 已标记为人工抽审通过')
else:
    print(__doc__)
