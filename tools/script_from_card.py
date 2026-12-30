"""
从卡片写剧本：为指定爻生成「写剧本」提示词。写剧本这一步由 AI 完成，本脚本只负责把材料备齐、守住前置条件。

用法：
  python script_from_card.py 001-1 001-2        按卡号
  python script_from_card.py ep101 ep102        按集号
  python script_from_card.py --force 001-1      已有剧本也重新生成（覆盖旧稿前想清楚）

前置条件（不满足就拒绝）：
  - 爻卡已通过交叉审（ai-approved）或人工抽审（approved）
  - 该爻还没有剧本；已有且在旧稿清单里，提示先备份；加 --force 才覆盖

每张卡输出一份提示词到 season/cards/_review/script-<卡号>.md，派一个子代理读它执行。
"""
import json, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
ROOT = os.path.normpath(os.path.join(HERE, '..')); SEASON = os.path.join(ROOT, 'season')
config = json.load(open(os.path.join(SEASON, 'config.json'), encoding='utf-8'))
series = json.load(open(os.path.join(SEASON, 'series.json'), encoding='utf-8'))
P = os.environ.get('YJ_PROJECT', r'D:\yijing-video')
args = sys.argv[1:]; force = '--force' in args; ids = [a for a in args if not a.startswith('--')]
args_structure = next((a.split('=', 1)[1] for a in args if a.startswith('--structure=')), None)   # --structure=misread|debate|failure 强制结构型
assert args_structure in (None, 'misread', 'debate', 'failure'), '--structure 只能是 misread / debate / failure'
if not ids: print(__doc__); sys.exit(1)
tpl = open(os.path.join(ROOT, 'references', 'script-from-card.md'), encoding='utf-8').read()
short = {e['id']: e for e in series['episodes_short']}
legacy = config.get('legacy_scripts', {}); legacy = set(legacy['ids'] if isinstance(legacy, dict) else legacy)
os.makedirs(os.path.join(SEASON, 'cards', '_review'), exist_ok=True); made = []
for a in ids:
    cid = a if re.fullmatch(r'\d{3}-\d', a) else None
    if cid is None:
        e = short.get(a)
        if not e: print(f'跳过 {a}：不在全书目录里'); continue
        cid = f"{e['hex']:03d}-{e['yao']}"; eid = a
    eid = 'ep' + str(int(cid[:3])) + f'{int(cid[-1]):02d}'
    card_p = os.path.join(SEASON, 'cards', cid + '.json')
    if not os.path.exists(card_p):
        print(f'跳过 {cid}：还没有爻卡。先 python tools/build_cards.py {int(cid[:3])} {cid[-1]}，再按 card-guide.md 压卡、交叉审'); continue
    card = json.load(open(card_p, encoding='utf-8'))
    st = (card.get('review') or {}).get('status')
    if st not in ('ai-approved', 'approved'):
        print(f'跳过 {cid}：爻卡状态是「{st}」，没通过交叉审不能写剧本'); continue
    script = os.path.join(P, 'content', f'{eid}.json')
    if os.path.exists(script) and not force:
        why = '它是旧稿' if eid in legacy else '已有剧本'
        print(f'跳过 {cid}：{eid}.json 已存在（{why}）。确认要覆盖就加 --force'); continue
    # 结构建议：史例里有败亡 → 反例型；否则分歧型（写手觉得分歧不值得讲可退回反误读型）。--structure 可强制
    fail_kw = re.compile(r'敗|败|亡|凶|殺|杀|叛|禍|祸')
    suggest = 'failure' if any(fail_kw.search(s.get('line', '')) for s in card.get('story_candidates', [])) else 'debate'
    if args_structure: suggest = args_structure
    tpl = tpl.replace('{SKILL_DIR}', ROOT)      # 模板里不写绝对路径，生成时按本机位置填入
    # 卦级规划：这一爻在六步里的位置、上一步是什么、建议结构型
    plan_p = os.path.join(SEASON, 'plan', f'{int(cid[:3]):03d}.json')
    if os.path.exists(plan_p):
        pl = json.load(open(plan_p, encoding='utf-8')); k = int(cid[-1])
        step = next((x for x in pl['steps'] if x['yao'] == k), None); prev = next((x for x in pl['steps'] if x['yao'] == k - 1), None) if k > 1 else None
        plan_txt = f"「{pl['name']}」卦眼：{pl['eye']}\n本爻是第 {k} 步「{step['word'] if step else ''}」：{step['line'] if step else ''}" + (f"\n上一步是「{prev['word']}」：{prev['line']}" if prev else '') + f"\n下一卦为什么来：{pl['xugua']['why']}"
        if plan_txt_structure := (pl.get('structure') or {}).get(k): suggest = plan_txt_structure if not args_structure else suggest
    else:
        plan_txt = '（这一卦还没有卦级规划，先不写 step；但正式放行前必须有规划）'
    prompt = tpl.replace('{PLAN}', plan_txt)
    prompt = tpl.replace('{STRUCTURE}', {'misread': 'misread 反误读型', 'debate': 'debate 分歧型', 'failure': 'failure 反例型'}[suggest])
    prompt = prompt.replace('{HEX}', card['hex_name']).replace('{YAO}', card['yao_name']).replace('{EID}', eid).replace('{CID}', cid).replace('{K}', str(card['yao']))
    if eid in legacy: prompt += f'\n\n## 注意\n`{eid}` 目前登记为建卡前的旧稿，这次是用卡片重写。写完后由主控把它从旧稿清单移除。\n'
    out = os.path.join(SEASON, 'cards', '_review', f'script-{cid}.md'); open(out, 'w', encoding='utf-8').write(prompt)
    made.append((cid, eid, out)); print(f'{cid} {card["hex_name"]}·{card["yao_name"]} → {eid}  建议 {suggest}  提示词：{out}')
print(f'\n共 {len(made)} 份。下一步：用 subagent 工具，每份提示词派一个子代理，让它读该文件并照做。')
