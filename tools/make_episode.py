"""
一条命令出一集：校验 → 配音 → 渲染 → 响度归一 → 成片检查 → 发布文案 → 全季校验 → 审片页。
任何一步不过就停，不带病出片。

用法（在常驻工程目录下）：
  python <技能>/tools/make_episode.py ep101 ep102          # 出这几集
  python <技能>/tools/make_episode.py ep101 --skip-render   # 只到配音，先出静帧看
  python <技能>/tools/make_episode.py ep101 --from-card     # 没有剧本：先打印「从卡片写剧本」的提示词位置然后退出

改了版式或组件之后，先跑 tools/selftest.py --visual 再批量出片。
"""
import argparse, json, os, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
P = os.environ.get('YJ_PROJECT', r'D:\yijing-video')
PY = sys.executable
ap = argparse.ArgumentParser(); ap.add_argument('ids', nargs='+'); ap.add_argument('--skip-render', action='store_true'); ap.add_argument('--from-card', action='store_true'); ap.add_argument('--no-sheet', action='store_true', help='不生成审片页')
args = ap.parse_args(); os.chdir(P)

def step(title, cmd, ok=lambda r: r.returncode == 0):
    r = subprocess.run(cmd, capture_output=True, text=True, encoding='utf-8', errors='replace')
    out = (r.stdout or '') + (r.stderr or '')
    good = ok(r)
    last = [l for l in out.strip().splitlines() if l.strip()]
    print(('  ✓ ' if good else '  ✗ ') + title + (('  ' + last[-1][:110]) if last else ''))
    if not good:
        print('\n'.join('      ' + l for l in last[-12:])); print(f'\n停在「{title}」，不带病出片。'); sys.exit(1)

summary = []
for eid in args.ids:
    src = os.path.join('content', f'{eid}.json')
    print(f'\n==== {eid} ====')
    if not os.path.exists(src):
        if args.from_card:
            subprocess.run([PY, os.path.join(HERE, 'script_from_card.py'), '--force', eid]); sys.exit(0)
        print('  没有剧本 content/' + eid + '.json；用 --from-card 从爻卡生成'); sys.exit(1)
    step('剧本校验', [PY, 'scripts/validate.py', src])
    step('配音与时间轴', [PY, 'scripts/tts.py', src])
    if not args.skip_render:
        mp4 = os.path.join('out', f'{eid}.mp4')
        step('渲染', ['npx.cmd', 'remotion', 'render', 'Episode', mp4, f'--props=src/data/episodes/{eid}.json'])
        step('响度归一', [PY, 'scripts/normalize.py', mp4])
        step('成片检查', [PY, 'scripts/check.py', mp4])
        step('发布文案', [PY, os.path.join(HERE, 'make_publish.py'), eid])
        d = json.load(open(os.path.join('src', 'data', 'episodes', f'{eid}.json'), encoding='utf-8'))
        summary.append((eid, sum(s['frames'] for s in d['scenes']) / d.get('fps', 30)))
    else:
        summary.append((eid, None))
step('全季一致性校验', [PY, os.path.join(HERE, 'season_check.py'), P], ok=lambda r: r.returncode == 0)
if not args.skip_render and not args.no_sheet:
    step('审片页', [PY, os.path.join(HERE, 'review_sheet.py'), *args.ids], ok=lambda r: True)
print('\n完成：' + '；'.join(f'{e} {f"{s:.0f}s" if s else "已配音"}' for e, s in summary))
print(f'下一步：看 out/{args.ids[0]}.sheet.jpg 和 out/review/{args.ids[0]}/index.html，有问题把审片页复制的意见贴给 AI。')
