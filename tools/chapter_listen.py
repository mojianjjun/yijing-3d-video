"""
篇级通听：把一篇里所有短视频的钩子配音按集序拼成一条音频，一分钟听完这篇的开头像不像一条线。

  python chapter_listen.py 1                # 第一篇：乾、坤、屯、蒙 24 集
  python chapter_listen.py 2 --ov           # 第二篇，前面先放该篇导览的开头一句
  python chapter_listen.py ep101 ep102 ...  # 指定集
输出 <工程>/out/review/listen-ch<N>.mp3 和同名 .txt（每集钩子一行，带集号与 step）

钩子音频取 tts.py 已合成的第一个场景文件（public/audio/<id>/01-*.mp3），没有的集跳过并提示。
"""
import glob, json, os, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.normpath(os.path.join(HERE, '..'))
P = os.environ.get('YJ_PROJECT') or r'D:\yijing-video'
series = json.load(open(os.path.join(ROOT, 'season', 'series.json'), encoding='utf-8'))
argv = sys.argv[1:]; use_ov = '--ov' in argv; ids = [a for a in argv if not a.startswith('--')]
if len(ids) == 1 and ids[0].isdigit():
    CN = ['一','二','三','四','五','六','七','八','九','十','十一']; key = CN[int(ids[0]) - 1] if ids[0].isdigit() else ids[0]
    ch = next(c for c in series['chapters'] if c['num'] == key)
    ids = [f"ep{h}{k:02d}" for h in ch['hexes'] for k in range(1, 7)]
    title = f"第{ch['num']}篇 · {ch['name']}"; outname = 'listen-ch' + str(CN.index(ch['num']) + 1)
else:
    title = '指定集'; outname = 'listen-misc'
clips, lines = [], []
if use_ov:
    ov = glob.glob(os.path.join(P, 'public', 'audio', 'ov01', '01-*.mp3'))
    if ov: clips.append(ov[0]); lines.append('导览 开头')
for eid in ids:
    f = sorted(glob.glob(os.path.join(P, 'public', 'audio', eid, '01-*.mp3')))
    src = os.path.join(P, 'content', f'{eid}.json')
    if not f or not os.path.exists(src): print(f'跳过 {eid}：没有钩子配音'); continue
    ep = json.load(open(src, encoding='utf-8')); sc = ep['scenes'][0]
    clips.append(f[0]); lines.append(f"{eid}  {sc.get('step', '')}  {sc.get('voice', '')}")
if not clips: print('没有可拼的音频'); sys.exit(1)
outdir = os.path.join(P, 'out', 'review'); os.makedirs(outdir, exist_ok=True)
lst = os.path.join(outdir, '_list.txt')
open(lst, 'w', encoding='utf-8').write('\n'.join("file '%s'" % c.replace('\\', '/') for c in clips) + '\n')
out = os.path.join(outdir, f'{outname}.mp3')
subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'concat', '-safe', '0', '-i', lst, '-c', 'copy', out], check=True)
open(os.path.join(outdir, f'{outname}.txt'), 'w', encoding='utf-8').write(title + '\n' + '\n'.join(lines) + '\n')
dur = subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', out], capture_output=True, text=True).stdout.strip()
print(f'{title}：{len(clips)} 条钩子，{float(dur):.0f} 秒 → {out}')
print('\n'.join(lines))
