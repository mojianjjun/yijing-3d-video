"""
审片页：把一条成片按场景各截一帧，生成一页本地网页，对着画面写意见，一键复制交给 AI 去改。

用法（在常驻工程目录下）：
  python <技能>/tools/review_sheet.py ep101 ep102        生成 out/review/<id>/index.html
  python <技能>/tools/review_sheet.py ep101 --open        生成后直接用默认浏览器打开

页面里：每个场景一张图 + 口播 + 意见框。写完点「复制全部意见」，把剪贴板内容贴给 AI。
意见格式是一行一个 JSON：{"ep":"ep101","scene":3,"type":"principle","note":"这字的读音不对"}。
不需要网络，不改任何成片。
"""
import argparse, html, json, os, subprocess, sys, webbrowser
ap = argparse.ArgumentParser(); ap.add_argument('ids', nargs='+'); ap.add_argument('--open', action='store_true')
args = ap.parse_args()
P = os.getcwd()
for eid in args.ids:
    epj = os.path.join(P, 'src', 'data', 'episodes', f'{eid}.json'); vid = os.path.join(P, 'out', f'{eid}.mp4')
    if not (os.path.exists(epj) and os.path.exists(vid)):
        print(f'跳过 {eid}：缺 out/{eid}.mp4 或 src/data/episodes/{eid}.json（先配音、渲染）'); continue
    ep = json.load(open(epj, encoding='utf-8')); d = os.path.join(P, 'out', 'review', eid); os.makedirs(d, exist_ok=True)
    acc = 0; rows = []
    for i, s in enumerate(ep['scenes'], 1):
        mid = acc + int(s['frames'] * 0.5); acc += s['frames']
        img = f'{i:02d}.jpg'
        subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-ss', f'{mid / ep.get("fps", 30):.3f}', '-i', vid, '-frames:v', '1', '-vf', 'scale=540:-1', '-q:v', '3', os.path.join(d, img)], check=False)
        fb = f"（这一句用了备用音色 {s['voiceFallback']['to'].split('-')[-1]}）" if s.get('voiceFallback') else ''
        rows.append(f'''<section><img src="{img}" loading="lazy"><div class="m"><div class="h">第 {i} 场 · {html.escape(s['type'])} · {s['frames'] / ep.get("fps", 30):.1f} 秒 {fb}</div>
<p>{html.escape(s.get('voice') or '（无口播）')}</p>
<div class="ov">{html.escape(json.dumps({k: v for k, v in (s.get('overlay') or {}).items() if k in ('title', 'subtitle', 'note', 'kicker')}, ensure_ascii=False)) if s.get('overlay') else ''}</div>
<input placeholder="对这一场的意见，没有就留空" data-scene="{i}" data-type="{s['type']}"></div></section>''')
    page = f'''<!doctype html><meta charset="utf-8"><title>审片 {eid}</title>
<style>body{{font-family:"Noto Serif SC","SimSun",serif;background:#F3EBD8;color:#1C1A17;margin:0;padding:20px;max-width:1100px}}
h1{{font-size:20px}} .tip{{color:#8A6D2A;font-size:14px}} section{{display:flex;gap:18px;background:#FBF6EA;border:1px solid #D6A84A;border-radius:6px;padding:14px;margin:14px 0}}
img{{width:300px;height:533px;object-fit:cover;border-radius:4px;flex:none}} .m{{flex:1}} .h{{color:#B23A2E;font-size:14px;margin-bottom:6px}} p{{font-size:16px;margin:6px 0}}
.ov{{color:#666;font-size:13px;word-break:break-all}} input{{width:100%;box-sizing:border-box;font-size:15px;padding:8px;margin-top:8px;border:1px solid #ccc;border-radius:4px}}
#bar{{position:sticky;top:0;background:#F3EBD8;padding:10px 0;border-bottom:1px solid #D6A84A}} button{{font-size:15px;padding:8px 16px;background:#B23A2E;color:#fff;border:0;border-radius:4px;cursor:pointer}} #st{{margin-left:12px;font-size:14px}}</style>
<h1>审片：{eid} {html.escape(ep.get('title', ''))}</h1>
<div class="tip">每场一张图（取该场正中一帧）。有意见就写，没有就留空。写完点下面的按钮，把复制的文字贴给 AI。</div>
<div id="bar"><button onclick="cp()">复制全部意见</button><span id="st"></span></div>
{''.join(rows)}
<script>
function cp(){{
  const ep={json.dumps(eid)}; const out=[];
  document.querySelectorAll('input[data-scene]').forEach(x=>{{ if(x.value.trim()) out.push({{ep:ep,scene:+x.dataset.scene,type:x.dataset.type,note:x.value.trim()}}); }});
  if(!out.length){{ document.getElementById('st').textContent='还没有写任何意见'; return; }}
  const t=out.map(o=>JSON.stringify(o)).join('\\n');
  navigator.clipboard.writeText(t).then(()=>document.getElementById('st').textContent=`已复制 ${{out.length}} 条意见，贴给 AI 即可`);
}}
</script>'''
    open(os.path.join(d, 'index.html'), 'w', encoding='utf-8').write(page)
    url = 'file:///' + os.path.join(d, 'index.html').replace('\\', '/')
    print(f'{eid}：{len(rows)} 场 → {url}')
    if args.open: webbrowser.open(url)
