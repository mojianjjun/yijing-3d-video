"""
爻卡人工抽审页：把要抽的卡渲染成一页本地网页，卡片与原始材料并排，看完点「通过 / 退回 / 有意见」，
一键复制结果交给 AI 回写。只读，不改任何卡片。

用法（任意目录）：
  python <技能>/tools/review_page.py                 # 默认每卦抽 1 张（取该卦读法最多、存疑点最多的那张）
  python <技能>/tools/review_page.py --all           # 全部未人工审过的卡
  python <技能>/tools/review_page.py 001-1 002-6     # 指定卡号
  python <技能>/tools/review_page.py --open          # 生成后直接打开
输出 season/cards/_review/抽审.html
"""
import argparse, html, json, os, sys, webbrowser
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.normpath(os.path.join(HERE, '..'))
CARDS = os.path.join(ROOT, 'season', 'cards'); RAW = os.path.join(CARDS, '_raw')
ap = argparse.ArgumentParser(); ap.add_argument('ids', nargs='*'); ap.add_argument('--all', action='store_true'); ap.add_argument('--open', action='store_true')
args = ap.parse_args()

def load(cid):
    p = os.path.join(CARDS, cid + '.json'); return json.load(open(p, encoding='utf-8')) if os.path.exists(p) else None
pending = [f[:-5] for f in sorted(os.listdir(CARDS)) if f[0].isdigit() and (load(f[:-5]) or {}).get('review', {}).get('status') in ('ai-approved', 'rework')]
if args.all: ids = pending
elif args.ids: ids = args.ids
else:
    by_hex = {}
    for cid in pending:
        c = load(cid); by_hex.setdefault(c['hex'], []).append((len(c.get('risks', [])), len(c.get('readings', [])), cid))
    ids = [max(v)[2] for v in by_hex.values()]        # 每卦抽存疑点最多的那张
esc = lambda s: html.escape(str(s if s is not None else ''))
def raw_lookup(cid):
    p = os.path.join(RAW, cid + '.json'); return json.load(open(p, encoding='utf-8')) if os.path.exists(p) else None
blocks = []
for cid in ids:
    c = load(cid)
    if not c: continue
    raw = raw_lookup(cid) or {'excerpts': []}
    by_book = {e['book']: e for e in raw.get('excerpts', []) if e.get('found')}
    readings = ''.join(f'<div class="rd"><span class="who">{esc(r.get("author"))}</span>《{esc(r.get("book"))}》 <span class="gist">{esc(r.get("gist"))}</span><blockquote>{esc(r.get("quote"))}</blockquote></div>' for r in c.get('readings', []))
    principles = ''.join(f'<li>{esc(p.get("line"))}<span class="src">依据：{esc(p.get("basis") or p.get("source"))}</span></li>' for p in c.get('principles', []))
    stories = ''.join(f'<li><b>{esc(s.get("person"))}</b> {esc(s.get("line"))}</li>' for s in c.get('story_candidates', []))
    details = ''.join(f'<li><b>{esc(d.get("person"))}</b>《{esc(d.get("book"))}》：<q>{esc(d.get("quote"))}</q><span class="src"> {esc(d.get("note"))}</span></li>' for d in c.get('story_detail', []))
    risks = ''.join(f'<li>{esc(r)}</li>' for r in c.get('risks', []))
    excerpts = ''.join(f'<details><summary>《{esc(b)}》{esc(e["text"][:28])}…</summary><pre>{esc(e["text"][:1500])}</pre></details>' for b, e in by_book.items())
    blocks.append(f'''<section data-cid="{esc(cid)}">
<div class="head"><h2>{esc(cid)} {esc(c['hex_name'])}·{esc(c['yao_name'])}</h2><div class="jing">爻辞：{esc((c.get('jing') or {{}}).get('yao'))}</div>
<div class="verdict"><button data-v="approve">通过</button><button data-v="rework">退回</button><span class="state"></span></div></div>
<div class="cols"><div>
<h3>看点</h3><p>{esc(c.get('modern_gist'))}</p>
<h3>原则</h3><ol>{principles}</ol>
<h3>边界</h3><p>{esc((c.get('boundary') or {{}}).get('line'))}<span class="src">依据：{esc((c.get('boundary') or {{}}).get('basis'))}</span></p>
<h3>各家读法（{len(c.get('readings', []))} 家）</h3>{readings}
<h3>史例</h3><ol>{stories}</ol>
<h3>史例细节（刻本逐字核对过）</h3><ol class="det">{details}</ol>
<h3 class="risk">存疑点（这些不要上屏）</h3><ul>{risks}</ul>
<textarea placeholder="意见（可空）：哪条读法歪了、哪个史例不对、看点是不是真的" data-note></textarea>
</div><div class="raw"><h3>原始材料包（点开核对引文）</h3>{excerpts}</div></div></section>''')
page = f'''<!doctype html><meta charset="utf-8"><title>爻卡抽审</title>
<style>body{{font-family:"Noto Serif SC","SimSun",serif;background:#F3EBD8;color:#1C1A17;margin:0;padding:20px;max-width:1280px}}
h1{{font-size:22px}} h2{{font-size:20px;margin:0}} h3{{font-size:15px;color:#8A6D2A;margin:14px 0 6px}} .tip{{color:#8A6D2A;font-size:14px}}
section{{background:#FBF6EA;border:1px solid #D6A84A;border-radius:6px;padding:16px 20px;margin:16px 0}}
.head{{display:flex;align-items:center;gap:18px;flex-wrap:wrap}} .jing{{color:#4A433B}} .verdict{{margin-left:auto}}
button{{font-size:15px;padding:7px 16px;border:1px solid #B23A2E;background:#fff;color:#B23A2E;border-radius:4px;cursor:pointer;margin-left:6px}}
button.on{{background:#B23A2E;color:#fff}} button[data-v="approve"]{{border-color:#2E7D4A;color:#2E7D4A}} button[data-v="approve"].on{{background:#2E7D4A;color:#fff}}
.cols{{display:grid;grid-template-columns:1fr 1fr;gap:20px}} .raw details{{margin:6px 0}} summary{{cursor:pointer;color:#4A433B}} pre{{white-space:pre-wrap;font-size:13px;background:#F3EBD8;padding:8px;border-radius:4px}}
blockquote{{margin:4px 0 8px 0;padding:6px 10px;border-left:3px solid #D6A84A;background:#F7F1E3;font-size:14px}} .rd{{margin-bottom:8px}} .who{{color:#B23A2E;font-weight:bold}} .gist{{margin-left:6px}}
.src{{display:block;color:#666;font-size:13px}} .risk{{color:#B23A2E}} textarea{{width:100%;box-sizing:border-box;height:56px;margin-top:10px;font-size:14px;padding:6px;border:1px solid #ccc;border-radius:4px}}
#bar{{position:sticky;top:0;background:#F3EBD8;padding:10px 0;border-bottom:1px solid #D6A84A;z-index:2}} #st{{margin-left:12px;font-size:14px}}
@media(max-width:900px){{.cols{{grid-template-columns:1fr}}}}</style>
<h1>爻卡人工抽审（{len(blocks)} 张）</h1>
<div class="tip">每张看三件事：读法有没有歪、史例对不对、看点是不是真的。引文已在右边材料包里，点开可核。机器验收与独立交叉审都已过，这里只是兜底。点「通过」或「退回」，写完意见点下面的按钮，把复制的内容贴给 AI。</div>
<div id="bar"><button onclick="cp()">复制抽审结果</button><span id="st"></span></div>
{''.join(blocks)}
<script>
document.querySelectorAll('section').forEach(s=>{{
  s.querySelectorAll('button[data-v]').forEach(b=>b.onclick=()=>{{ s.querySelectorAll('button').forEach(x=>x.classList.remove('on')); b.classList.add('on'); s.dataset.v=b.dataset.v; }});
}});
function cp(){{
  const out=[]; document.querySelectorAll('section').forEach(s=>{{ if(!s.dataset.v) return; out.push({{id:s.dataset.cid, verdict:s.dataset.v, note:(s.querySelector('[data-note]')||{{}}).value||''}}); }});
  if(!out.length){{ document.getElementById('st').textContent='还没有点任何一张'; return; }}
  navigator.clipboard.writeText(out.map(o=>JSON.stringify(o)).join('\\n')).then(()=>document.getElementById('st').textContent=`已复制 ${{out.length}} 张的结论，贴给 AI 即可`);
}}
</script>'''
out = os.path.join(CARDS, '_review', '抽审.html'); open(out, 'w', encoding='utf-8').write(page)
url = 'file:///' + out.replace('\\', '/'); print(f'抽审页：{url}（{len(blocks)} 张：{"、".join(ids)}）')
if args.open: webbrowser.open(url)
