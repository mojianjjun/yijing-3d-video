"""
史例细节定位：按爻卡里的人物，到正史刻本里找有细节的段落（年份、地点、原话）。
产出 season/cards/_review/story-<卡号>.md，供填卡片的 story_detail 字段时使用。

用法：
  python story_detail.py                 # 全部爻卡
  python story_detail.py 001-1 001-4     # 指定卡号
规则：
  - 只读。书在 config.json 的 library 下的 公版注疏/Kanseki/<书名>/，按卡号人物选书（见 BOOK_OF）
  - 人物找不到、或书不在本机（如《宋史》）就写明「待补」，不猜
  - 每段给出书名、文件、原文（去掉刻本标记），写进卡片的 quote 必须逐字来自这里
"""
import json, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
ROOT = os.path.normpath(os.path.join(HERE, '..')); SEASON = os.path.join(ROOT, 'season')
config = json.load(open(os.path.join(SEASON, 'config.json'), encoding='utf-8'))
KAN = os.path.join(config['library'], '公版注疏', 'Kanseki')

# 人物 → 搜索用别名 → 去哪部书找（按顺序）
BOOK_OF = {
    '漢高祖': (['泗水亭長', '大丈夫當如此也', '高祖', '沛公'], ['史记']), '舜': (['漁雷澤', '舜耕歷山', '舜'], ['史记']),
    '夫子': (['孔子', '仲尼'], ['史记']),
    '孔子': (['孔子', '仲尼'], ['史记']), '周西伯': (['西伯', '文王'], ['史记']), '文王': (['西伯', '文王'], ['史记']),
    '宋襄公': (['宋襄公', '襄公'], ['史记', '春秋左传']), '堯': (['堯', '放勳'], ['史记']), '髙宗': (['髙宗', '高宗'], ['史记']),
    '昭烈': (['凡三往，乃見', '枉駕顧之', '昭烈', '先主'], ['三国志蜀书']), '伊尹': (['伊尹', '阿衡'], ['史记']), '周公': (['周公', '旦'], ['史记']),
    '沛公': (['泗水亭長', '大丈夫當如此也', '高祖', '沛公'], ['史记']),
    '晉文公': (['晉文公', '重耳'], ['史记', '春秋左传']), '南蒯': (['南蒯'], ['春秋左传', '史记']),
    '子服惠伯': (['子服惠伯', '惠伯'], ['春秋左传']), '曹髦': (['曹髦', '高貴鄉公'], ['三国志']), '蔡墨': (['蔡墨'], ['春秋左传', '史记']),
    '呂端': (['呂端'], ['宋史']), '王介甫': (['王介甫', '王安石'], ['宋史']),
    # 屯、蒙两卦新增
    '秦始皇': (['始皇', '秦始皇'], ['史记']), '漢武帝': (['孝武皇帝', '武帝', '上乃'], ['史记']), '盤庚': (['盤庚'], ['史记']),
    '周宣': (['宣王'], ['史记']), '魯昭公': (['魯昭公', '昭公'], ['史记']), '太公': (['太公望', '師尚父', '吕尚'], ['史记']),
    '孔明': (['凡三往，乃見', '枉駕顧之', '孔明', '亮'], ['三国志蜀书']), '張橫渠': (['張載', '橫渠'], ['宋史']), '李椿': (['李椿'], ['宋史']),
    '秋胡': (['秋胡'], ['列女傳']), '虞翻': (['虞翻'], ['三国志']), '郭子儀': (['郭子儀'], ['舊唐書']), '竇融': (['竇融'], ['後漢書']), '陳琳': (['陳琳'], ['後漢書']), '陳嬰': (['陳嬰'], ['史記']),
}
# 刻本正文是纯中文；西文都是校勘标记（版本、页码、译者），整体去掉最稳
MARK = re.compile(r'[\x00-\x7F]+')
# 有细节的段落：含引语、年岁、里数、人数、地名后的动作
DETAIL = re.compile(r'[「」]|【|[一二三四五六七八九十百千]+[年歲月日里人乘匹]|曰|於|葬|生|卒|伐|奔|殺|盟')
# 每个人物优先看哪部分：史记 _100 本纪、_300 書、_400 世家、_500 列传；三国志按卷
PART = {'漢高祖': ['100'], '舜': ['100'], '堯': ['100'], '周西伯': ['100'], '文王': ['100'], '髙宗': ['100'],
        '宋襄公': ['400', '100'], '晉文公': ['400', '100'], '孔子': ['400'], '夫子': ['400'],
        '伊尹': ['100'], '周公': ['100', '400'], '南蒯': [], '子服惠伯': [], '蔡墨': [], '曹髦': [], '昭烈': [], '沛公': ['100'], '呂端': [], '王介甫': [], '秦始皇': ['100'], '漢武帝': ['100'], '盤庚': ['100'], '周宣': ['100'], '魯昭公': ['400'], '太公': ['400'], '張橫渠': [], '李椿': [], '秋胡': [], '虞翻': [], '郭子儀': [], '竇融': [], '陳琳': [], '陳嬰': ['031']}

def flat(book):
    d = os.path.join(KAN, book)
    if not os.path.isdir(d): return None
    out = []
    for f in sorted(os.listdir(d)):
        if f.endswith('.txt'):
            out.append((f, MARK.sub('', open(os.path.join(d, f), encoding='utf-8', errors='ignore').read()).replace('¶', '')))
    return out

def find(book, alias, limit=4, win=70, prefer=None):
    hits = []
    for f, t in flat(book):
        if prefer and book == '史记' and not any(('_' + p) in f for p in prefer):
            continue                                   # 史记按本纪 / 世家 / 列传分流，只看该人物该在的部分
        for m in re.finditer(re.escape(alias), t):
            a, b = max(0, m.start() - win), min(len(t), m.end() + win)
            seg = t[a:b]
            score = len(DETAIL.findall(seg)) + (2 if '曰' in seg else 0) + (2 if '「' in seg else 0)
            hits.append((score, f, m.start(), seg))
    hits.sort(key=lambda x: -x[0])
    picked = []
    for s, f, pos, seg in hits:            # 同一文件里位置相近的段落只留一段
        if all(not (pf == f and abs(pp - pos) < 200) for _, pf, pp, _ in picked) and len(picked) < limit:
            picked.append((s, f, pos, seg))
    return picked

def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    cards = args or [f[:-5] for f in sorted(os.listdir(os.path.join(SEASON, 'cards'))) if f[0].isdigit() and f.endswith('.json')]
    os.makedirs(os.path.join(SEASON, 'cards', '_review'), exist_ok=True)
    for cid in cards:
        c = json.load(open(os.path.join(SEASON, 'cards', cid + '.json'), encoding='utf-8'))
        lines = [f'# {cid} {c["hex_name"]}·{c["yao_name"]} 史例细节材料\n', '> 每段都来自刻本，已去掉版面标记。写进卡片 story_detail 的 quote 必须逐字复制这里的文字（可截取连续一段），并注明书名与文件。\n']
        for s in c.get('story_candidates', []):
            p = s['person']; spec = BOOK_OF.get(p)
            lines.append(f'\n## {p}　卡片梗概：「{s.get("line", "")}」')
            if not spec: lines.append('未登记别名，待补。'); continue
            aliases, books = spec; found = False; prefer = PART.get(p, [])
            for book in books:
                if not os.path.isdir(os.path.join(KAN, book)): continue
                for a in aliases:
                    for sc, f, pos, seg in find(book, a, prefer=prefer):
                        found = True; lines.append(f'- 《{book}》{f[:-4]}（细节分 {sc}）：{seg}')
            if not found: lines.append(f'本机没有可查的书（{ "、".join(books) }），待补。')
        out = os.path.join(SEASON, 'cards', '_review', f'story-{cid}.md'); open(out, 'w', encoding='utf-8').write('\n'.join(lines))
        print(cid, '→', out, f'（{len(lines)} 行）')


if __name__ == '__main__':
    main()
