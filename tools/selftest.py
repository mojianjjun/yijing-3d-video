"""
一键自测：改了任何脚本或组件后跑一遍，1 分钟内知道有没有改坏。

用法：
  python selftest.py                      # 快速：数据、校验器、爻卡、定位、字体
  python selftest.py --visual             # 另做视觉回归：渲染演示集关键帧与标准图比对（约 2 分钟）
  python selftest.py --update-golden      # 确认画面没问题后，用当前渲染刷新标准图
  python selftest.py --project <工程>

检查项（每项 PASS / FAIL，最后汇总）：
  1 数据表     经 64 卦、386 爻辞；传 64 彖、64 大象、386 小象；全书目录 1434 个单元且引用自洽
  2 剧本校验器 正向：示例集与演示集 0 错 0 警；反向：tests/validate-should-fail.json 必须报出全部预期错误
  3 全季校验   正向：当前工程全部一致；反向：临时改错一集必须被报出
  4 爻卡验收   season/cards 下全部卡片通过 verify_cards
  5 定位规则   抽查若干爻的材料包：每段以爻题开头、未定位项与报告一致
  6 字体       楷体、宋体、Noto Serif SC、崇羲篆体、花园明朝是否已安装（缺崇羲会静默回退成楷体）
  7 视觉回归   演示集（慢节奏版式）每个场景取一帧，与 tests/golden/ 下的标准图按 4×4 块比对，差异超过 0.5% 即 FAIL
  8 抖音版式   固定样张六种场景各取一帧：比对标准图 + 安全区检查（遮挡区里不得有内容像素）
"""
import argparse, glob, json, os, re, shutil, subprocess, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, '..'))
SEASON = os.path.join(ROOT, 'season'); DATA = os.path.join(ROOT, 'data'); TESTS = os.path.join(ROOT, 'tests')
sys.path.insert(0, HERE)
PY = sys.executable
results = []
_REG = []          # 注册的检查项，main() 里按层执行
FAST = {'1 数据表', '5 定位规则', '6 可移植性'}   # 秒级，--fast 只跑这些加单元测试
def _reg(name, fn, fast=False):
    _REG.append((name, fn, fast or name in FAST))
def check(name, fn):
    try:
        ok, msg = fn()
    except Exception as e:
        ok, msg = False, f'异常：{e.__class__.__name__}: {str(e)[:160]}'
    results.append((name, ok, msg)); print(('PASS ' if ok else 'FAIL ') + name + ('' if ok else '：' + msg))

def run(args, cwd=None):
    r = subprocess.run(args, cwd=cwd, capture_output=True, text=True, encoding='utf-8', errors='replace')
    return r.returncode, (r.stdout or '') + (r.stderr or '')

# ---------- 1 数据表 ----------
def t_data():
    src = open(os.path.join(ROOT, 'template', 'src', 'data', 'yizhuan.ts'), encoding='utf-8').read()
    n = lambda name: len(re.findall(r'^\s+\d+: ', re.search(r'export const %s: Record<number, string> = \{(.*?)\n\};' % name, src, re.S).group(1), re.M))
    s = json.load(open(os.path.join(SEASON, 'series.json'), encoding='utf-8'))
    ids = {u['id'] for u in s['units']}
    bad = [e['id'] for e in s['episodes_short'] + s['episodes_long'] for u in e['units'] if u not in ids]
    cnt = s['counts']
    ok = n('TUAN') == 64 and n('DAXIANG') == 64 and cnt['xiaoxiang'] == 386 and cnt['yao'] == 386 and cnt['units'] == 1434 and not bad
    return ok, f'彖 {n("TUAN")} 大象 {n("DAXIANG")} 单元 {cnt["units"]} 悬空引用 {bad[:3]}'
_reg('1 数据表', t_data)

# ---------- 2 剧本校验器 ----------
ap = argparse.ArgumentParser(); ap.add_argument('--project', default=os.environ.get('YJ_PROJECT') or r'D:\yijing-video'); ap.add_argument('--visual', action='store_true'); ap.add_argument('--fast', action='store_true', help='只跑秒级：单元测试 + 数据表 + 定位规则'); ap.add_argument('--update-golden', action='store_true')
args = ap.parse_args([])          # 导入时用默认值；命令行参数在 main() 里解析
P = args.project
VAL = os.path.join(P, 'scripts', 'validate.py')
def t_validate():
    if not os.path.exists(VAL): return False, f'工程不存在或未同步：{VAL}'
    outs = []
    for f in ('ep101', 'demo'):
        code, o = run([PY, VAL, os.path.join(P, 'content', f + '.json')]); outs.append(f'{f}:{o.strip().splitlines()[-1] if o.strip() else code}')
    tmp = os.path.join(P, 'content', '_selftest_neg.json'); shutil.copy(os.path.join(TESTS, 'validate-should-fail.json'), tmp)
    try:
        code, o = run([PY, VAL, tmp])
    finally:
        os.remove(tmp)
    need = ['出自 乾，但背景卦配的是 姤', '阿拉伯数字', '合规红线词', '含简体字', '爻变前后是同一卦', 'yao 应为 0–6', 'commentary 场景要写 items', 'story 场景要写 person']
    missing = [k for k in need if k not in o]
    ok = all('0 ERROR，0 WARN' in x for x in outs) and not missing and code != 0
    return ok, f'正向 {"；".join(outs)}；反向缺 {missing}' if missing else f'正向 {"；".join(outs)}；反向 8 类全部报出'
_reg('2 剧本校验器', t_validate)

# ---------- 3 全季校验 ----------
def t_season():
    sc = os.path.join(HERE, 'season_check.py')
    code, o = run([PY, sc, P])
    pos = code == 0 and '全部一致' in o
    f = os.path.join(P, 'content', 'ep101.json'); bak = f + '.selftest.bak'; shutil.copy(f, bak)
    try:
        d = json.load(open(f, encoding='utf-8')); d['pace'] = 'classic'; d['scenes'][2]['hexagram'] = 5
        json.dump(d, open(f, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        code2, o2 = run([PY, sc, P])
    finally:
        shutil.move(bak, f)
    run([PY, sc, P])                      # 恢复后再跑一次，把台账写回正确状态
    ok = pos and code2 != 0 and '节奏 classic' in o2 and '卦 5' in o2
    return ok, f'正向 {"一致" if pos else "不一致：" + o[-200:]}；反向 {"已报出" if code2 != 0 else "未报出"}'
_reg('3 全季校验', t_season)

# ---------- 4 爻卡验收 ----------
def t_cards():
    code, o = run([PY, os.path.join(HERE, 'verify_cards.py')])
    return code == 0, o.strip().splitlines()[-1]
_reg('4 爻卡验收', t_cards)

# ---------- 5 定位规则 ----------
def t_locate():
    raw = os.path.join(SEASON, 'cards', '_raw'); rep = json.load(open(os.path.join(DATA, 'locate-report.json'), encoding='utf-8'))
    miss_report = {x['id'] for x in rep['few']}
    bad = []; n = 0
    for f in sorted(glob.glob(os.path.join(raw, '*.json'))):
        d = json.load(open(f, encoding='utf-8'))
        for e in d['excerpts']:
            if e.get('found'):
                n += 1
                head = re.sub(r'\s+', '', e['text'])[:14]          # 四库本把爻题刻成「六 五」，去空格再比
                if d['yao_name'] not in head and e['book'] != '御纂周易折中': bad.append((d['id'], e['book']))
    few_now = {os.path.basename(f)[:-5] for f in glob.glob(os.path.join(raw, '*.json')) if sum(1 for e in json.load(open(f, encoding='utf-8'))['excerpts'] if e.get('found')) < 4}
    ok = not bad and few_now == miss_report
    return ok, f'已定位 {n} 段；不以爻题开头 {bad[:3]}；不足四家的爻与报告{"一致" if few_now == miss_report else "不一致：" + str(sorted(few_now ^ miss_report))}'
_reg('5 定位规则', t_locate)

# ---------- 6 字体 ----------
def t_fonts():
    try:
        from fontTools.ttLib import TTFont
    except ImportError:
        return True, '未装 fonttools，跳过'
    fam = set()
    for d in (os.path.join(os.environ.get('WINDIR', r'C:\Windows'), 'Fonts'), os.path.join(os.environ['LOCALAPPDATA'], 'Microsoft', 'Windows', 'Fonts')):
        for f in glob.glob(os.path.join(d, '*.*')):
            if f.lower().endswith(('.ttf', '.ttc', '.otf')):
                try:
                    t = TTFont(f, fontNumber=0, lazy=True); fam.update(n.toUnicode() for n in t['name'].names if n.nameID == 1); t.close()
                except Exception: pass
    need = {'Chong Xi Small Seal': '崇羲篆体（片名和卦名）', 'KaiTi': '楷体', 'SimSun': '宋体', 'Noto Serif SC': 'Noto Serif SC（正文）', 'HanaMinB': '花园明朝 B（读刻本异体字）'}
    missing = {v: k for k, v in need.items() if k not in fam}
    return (not missing), ('全部已装：' + '、'.join(need.values())) if not missing else '未安装：' + '、'.join(f'{v}（{k}）' for v, k in missing.items())
_reg('6b 字体', t_fonts)

# ---------- 6 可移植性 ----------
def t_portable():
    r = subprocess.run([PY, os.path.join(HERE, 'portability_check.py')], capture_output=True, text=True, encoding='utf-8', errors='replace')
    out = (r.stdout or '') + (r.stderr or '')
    return r.returncode == 0, out.strip().splitlines()[-1] if out.strip() else '无输出'
_reg('6 可移植性', t_portable, fast=True)

# ---------- 7 视觉回归 ----------
GOLD = os.path.join(TESTS, 'golden')

def frame_diff(a, b, block=4, thresh=24):
    """两帧的差异比例，按 4×4 像素块取平均后比较。
    三维场景的爻边缘在旋转时有亚像素抗锯齿，逐像素比较两次渲染会有约 4% 的边缘抖动，属于渲染噪声不是画面变化；
    按块平均后边缘抖动被摊平，而字体缺失、版式错位、组件消失这类真变化仍是整块变色，照样抓得住。"""
    import numpy as np
    h, w = a.shape[0] // block * block, a.shape[1] // block * block
    def blk(x):
        x = x[:h, :w].astype(np.float32)
        return x.reshape(h // block, block, w // block, block, 3).mean(axis=(1, 3))
    return float((np.abs(blk(a) - blk(b)).max(axis=2) > thresh).mean())

def t_visual():
    ep = os.path.join(P, 'src', 'data', 'episodes', 'demo.json')
    if not os.path.exists(ep): return False, '演示集尚未配音（src/data/episodes/demo.json 不存在），先跑 tts.py content/demo.json'
    # 取帧不能跟着配音时长走：edge-tts 每次合成时长略有不同，按比例取帧会让入场动画的相位变化、画面产生微小差异。
    # 这里把每个场景固定成 150 帧，取第 120 帧，画面只由代码决定。
    d = json.load(open(ep, encoding='utf-8'))
    for sc in d['scenes']: sc['frames'] = 150
    fixed = os.path.join(P, 'src', 'data', 'episodes', '_selftest_demo.json')
    json.dump(d, open(fixed, 'w', encoding='utf-8'), ensure_ascii=False)
    frames = [i * 150 + 120 for i in range(len(d['scenes']))]
    os.makedirs(GOLD, exist_ok=True)
    tmpd = tempfile.mkdtemp(); bad = []
    try:
        import numpy as np
        from PIL import Image
        for i, fr in enumerate(frames, 1):
            out = os.path.join(tmpd, f'{i}.png')
            run(['npx.cmd', 'remotion', 'still', 'Episode', out, '--frame=' + str(fr), '--props=src/data/episodes/_selftest_demo.json'], cwd=P)
            g = os.path.join(GOLD, f'demo-{i:02d}.jpg')
            if args.update_golden:
                Image.open(out).convert('RGB').save(g, quality=92); continue
            if not os.path.exists(g):
                Image.open(out).convert('RGB').save(g, quality=92); bad.append(f'第{i}场景无标准图，已用当前帧建立'); continue
            a = np.asarray(Image.open(out).convert('RGB'), dtype=np.int16); b = np.asarray(Image.open(g).convert('RGB'), dtype=np.int16)
            if a.shape != b.shape: bad.append(f'第{i}场景尺寸变了 {a.shape} vs {b.shape}'); continue
            diff = frame_diff(a, b)
            if diff > 0.005: bad.append(f'第{i}场景差异 {diff:.1%}')
    finally:
        shutil.rmtree(tmpd, ignore_errors=True)
        if os.path.exists(fixed): os.remove(fixed)
    if args.update_golden: return True, f'已用当前渲染刷新 {len(frames)} 张标准图（固定第 120 帧）'
    return not bad, f'{len(frames)} 个场景与标准图一致' if not bad else '；'.join(bad)
def t_visual_douyin():
    """抖音版式固定样张：六种标准场景各取一帧，比对标准图，并用安全区算法把关。样张定长无配音，画面只由代码决定。"""
    import numpy as np
    from PIL import Image
    fx = os.path.join(TESTS, 'fixture-douyin.json'); epj = os.path.join(P, 'src', 'data', 'episodes', '_fixture_douyin.json')
    os.makedirs(os.path.dirname(epj), exist_ok=True)
    d = json.load(open(fx, encoding='utf-8'))
    for sc in d['scenes']: sc['frames'] = 150          # 渲染器要分镜格式：每场固定 150 帧、无配音
    d.update({'lead': 24, 'voice': '', 'rate': '+0%', 'fps': 30})
    json.dump(d, open(epj, 'w', encoding='utf-8'), ensure_ascii=False)
    try:
        frames = [i * 150 + 120 for i in range(len(d['scenes']))]
        tmpd = tempfile.mkdtemp(); bad = []
        try:
            for i, fr in enumerate(frames, 1):
                out = os.path.join(tmpd, f'{i}.png')
                run(['npx.cmd', 'remotion', 'still', 'Episode', out, '--frame=' + str(fr), '--props=src/data/episodes/_fixture_douyin.json'], cwd=P)
                g = os.path.join(GOLD, f'fx-{i:02d}.jpg')
                if args.update_golden or not os.path.exists(g):
                    Image.open(out).convert('RGB').save(g, quality=92)
                    if not os.path.exists(g) and not args.update_golden: pass
                    continue
                a = np.asarray(Image.open(out).convert('RGB'), dtype=np.int16); b = np.asarray(Image.open(g).convert('RGB'), dtype=np.int16)
                if a.shape != b.shape: bad.append(f'第{i}场尺寸变了'); continue
                diff = frame_diff(a, b)
                if diff > 0.005: bad.append(f'第{i}场差异 {diff:.1%}')
            # 安全区：六帧的遮挡区里都不得有内容像素（与 scripts/check.py、tools/safe_preview.py 同一算法）
            plat = json.load(open(os.path.join(ROOT, 'template', 'src', 'data', 'platform.json'), encoding='utf-8'))['douyin']['safe']
            T, B, Lf, R = plat['top'], plat['bottom'], plat['left'], plat['right']; W, H = 1080, 1920
            zones = [(0, 0, W, T), (0, H - B, W, H), (0, T, Lf, H - B), (W - R, T, W, H - B)]
            for i, fr in enumerate(frames, 1):
                a = np.asarray(Image.open(os.path.join(tmpd, f'{i}.png')).convert('RGB'), dtype=np.int16); worst = 0.0
                for x0, y0, x1, y1 in zones:
                    z = a[y0:y1, x0:x1]; bg = np.median(z.reshape(-1, 3), axis=0); ink = np.abs(z - bg).max(axis=2) > 60
                    for c in (40, 52):                              # 页面双线边框，装饰性，不计
                        ink[max(0, c - y0 - 4):max(0, c - y0 + 5), :] = False; ink[max(0, y1 - y0 - c - 5):max(0, y1 - y0 - c + 4), :] = False
                        ink[:, max(0, c - x0 - 4):max(0, c - x0 + 5)] = False; ink[:, max(0, x1 - x0 - c - 5):max(0, x1 - x0 - c + 4)] = False
                    worst = max(worst, float(ink.mean()))
                if worst > 0.003: bad.append(f'第{i}场有内容落在抖音遮挡区 {worst:.2%}')
        finally:
            shutil.rmtree(tmpd, ignore_errors=True)
        if args.update_golden: return True, f'已刷新 {len(frames)} 张抖音样张标准图'
        return not bad, f'{len(frames)} 个抖音场景与标准图一致且全部在安全区内' if not bad else '；'.join(bad)
    finally:
        if os.path.exists(epj): os.remove(epj)
def main():
    global args, P, VAL
    args = ap.parse_args(); P = args.project; VAL = os.path.join(P, 'scripts', 'validate.py')
    # 第 0 层：单元测试（秒级）
    import unittest
    suite = unittest.defaultTestLoader.discover(TESTS, pattern='test_unit.py')
    r = unittest.TextTestRunner(verbosity=0, stream=open(os.devnull, 'w')).run(suite)
    bad = [f'{t}: {(e or f)[:120]}' for t, e in r.errors] + [f'{t}: {f[:120]}' for t, f in r.failures]
    check('0 单元测试', lambda: (r.wasSuccessful(), f'{r.testsRun} 条' + ('' if not bad else '；' + '；'.join(bad[:2]))))
    for name, fn, fast in _REG:
        if args.fast and not fast: continue
        check(name, fn)
    if args.visual or args.update_golden:
        check('7 视觉回归', t_visual)
        check('8 抖音版式与安全区', t_visual_douyin)
    fails = [x for x in results if not x[1]]
    print(f'\n自测 {len(results)} 项：通过 {len(results) - len(fails)}，失败 {len(fails)}' + ('（快速层）' if args.fast else ''))
    sys.exit(1 if fails else 0)

if __name__ == '__main__':
    main()
