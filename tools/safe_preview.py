"""
安全区预览：把成片的某一帧叠上平台界面的遮挡区（红色半透明），一眼看出哪些内容会被抖音盖住。

用法（在常驻工程目录下）：
  python <技能>/tools/safe_preview.py out/ep101.mp4              # 取正中一帧
  python <技能>/tools/safe_preview.py out/ep101.mp4 --times 2,12,25   # 取指定秒数的几帧
  python <技能>/tools/safe_preview.py some.png --pace douyin         # 已有的一帧
输出 out/review/<名字>-safe-<秒>.jpg，并打印每个遮挡区里的「内容像素」占比（>0.1% 就是有东西被挡）。
"""
import os, argparse, json, os, subprocess, sys, tempfile
from PIL import Image, ImageDraw, ImageFont
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
platform = json.load(open(os.path.join(HERE, '..', 'template', 'src', 'data', 'platform.json'), encoding='utf-8'))

ap = argparse.ArgumentParser(); ap.add_argument('src'); ap.add_argument('--pace', default='douyin'); ap.add_argument('--times', default=None)
args = ap.parse_args()
safe = platform[args.pace]['safe']; T, B, Lf, R = safe['top'], safe['bottom'], safe['left'], safe['right']
W, H = 1080, 1920

def ink_ratio(img, box, ignore_bands=True):
    """遮挡区里「内容像素」的占比。内容 = 与画面底色差很多的像素；页面边框线（已知的细线）不算。"""
    x0, y0, x1, y1 = box
    a = np.asarray(img.convert('RGB'), dtype=np.int16)[y0:y1, x0:x1]
    bg = np.median(a.reshape(-1, 3), axis=0)              # 该区域自身的底色
    ink = (np.abs(a - bg).max(axis=2) > 60)
    if ignore_bands:
        # 页面双线边框：距边 40 与 52 像素的两条细线，装饰性，不携带信息
        for c in (40, 52):
            ink[max(0, c - y0 - 4):max(0, c - y0 + 5), :] = False
            ink[max(0, y1 - y0 - c - 5):max(0, y1 - y0 - c + 4), :] = False
            ink[:, max(0, c - x0 - 4):max(0, c - x0 + 5)] = False
            ink[:, max(0, x1 - x0 - c - 5):max(0, x1 - x0 - c + 4)] = False
    return float(ink.mean())

def report(img):
    zones = {'顶部': (0, 0, W, T), '底部': (0, H - B, W, H), '左侧': (0, T, Lf, H - B), '右侧': (W - R, T, W, H - B)}
    return {k: ink_ratio(img, v) for k, v in zones.items()}

def annotate(img, out, title):
    ov = Image.new('RGBA', img.size, (0, 0, 0, 0)); d = ImageDraw.Draw(ov)
    red = (220, 40, 30, 110)
    d.rectangle([0, 0, W, T], fill=red); d.rectangle([0, H - B, W, H], fill=red)
    d.rectangle([0, T, Lf, H - B], fill=red); d.rectangle([W - R, T, W, H - B], fill=red)
    d.rectangle([Lf, T, W - R, H - B], outline=(30, 160, 70, 230), width=4)
    base = img.convert('RGBA'); base.alpha_composite(ov)
    try: font = ImageFont.truetype(os.path.join(os.environ.get('WINDIR', r'C:\Windows'), 'Fonts', 'msyh.ttc'), 30)
    except Exception: font = ImageFont.load_default()
    dr = ImageDraw.Draw(base); dr.text((Lf + 16, H - B - 44), f'安全区 {W - Lf - R}×{H - T - B}　红=被界面挡住　{title}', fill=(30, 110, 50, 255), font=font)
    base.convert('RGB').save(out, quality=90)

tmp = tempfile.mkdtemp(); frames = []
if args.src.lower().endswith(('.png', '.jpg', '.jpeg')):
    frames = [(args.src, None)]
else:
    dur = float(subprocess.check_output(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'default=nw=1:nk=1', args.src]).decode().strip())
    times = [float(x) for x in args.times.split(',')] if args.times else [dur / 2]
    for t in times:
        f = os.path.join(tmp, f'{t:.1f}.png')
        subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-ss', f'{t:.3f}', '-i', args.src, '-frames:v', '1', f], check=True); frames.append((f, t))
os.makedirs('out/review', exist_ok=True); worst = 0.0
for f, t in frames:
    img = Image.open(f)
    rep = report(img); worst = max(worst, max(rep.values()))
    out = os.path.join('out', 'review', f"{os.path.splitext(os.path.basename(args.src))[0]}-safe{'' if t is None else f'-{t:g}s'}.jpg")
    annotate(img, out, f'{os.path.basename(args.src)}' + (f' 第 {t:g} 秒' if t is not None else ''))
    print(f'{out}  遮挡区内容占比：' + '  '.join(f'{k} {v:.2%}' for k, v in rep.items()))
print('结论：' + ('全部落在安全区内' if worst < 0.001 else f'有内容落在遮挡区（最大 {worst:.2%}）'))
