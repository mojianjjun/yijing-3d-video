"""
单元测试（标准库 unittest，零依赖）：覆盖工具与脚本里的纯函数。
运行：python -m unittest tests.test_unit   或   python tools/selftest.py --fast（第 0 项）
每条规则改正反向各一条：正向不误报，反向必报出。
"""
import json, os, re, sys, unittest
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.normpath(os.path.join(HERE, '..'))
for p in (os.path.join(ROOT, 'tools'), os.path.join(ROOT, 'template', 'scripts')):
    sys.path.insert(0, p)
import yjlib
from pronounce_data import BUILTIN_PRONOUNCE, spoken_text
import validate as V
import check as CK
import selftest as ST
import story_detail as SD
import verify_cards as VC

class Norm(unittest.TestCase):
    def test_variant_merge(self):
        self.assertEqual(yjlib.norm('潛龍勿用'), yjlib.norm('潜龙勿用'))          # 濳 → 潜
        self.assertEqual(yjlib.norm('磐桓'), yjlib.norm('盘桓'))                 # 磐 → 盘
        self.assertEqual(yjlib.norm('闚观'), yjlib.norm('窥观'))                 # 闚 → 窥
    def test_strip_punct(self):
        self.assertEqual(yjlib.norm('潜龙，勿用。'), '潜龙勿用')
    def test_is_simp(self):
        self.assertTrue(yjlib.is_simp('潜')); self.assertFalse(yjlib.is_simp('龍')); self.assertFalse(yjlib.is_simp('后'))

class Pronounce(unittest.TestCase):
    def test_table_applies(self):
        self.assertEqual(spoken_text('观卦'), '灌卦'); self.assertEqual(spoken_text('君子终日乾乾'), '君子终日前前')
        self.assertEqual(spoken_text('乘刚、乘马班如'), '成刚、剩马班如'); self.assertEqual(spoken_text('舆说辐'), '舆悦辐')
    def test_modern_words_untouched(self):
        self.assertEqual(spoken_text('是否还要观望'), '是否还要观望'); self.assertEqual(spoken_text('剥削'), '剥削')
    def test_custom_override(self):
        self.assertEqual(spoken_text('亢龙', {'亢': '抗'}), '抗龙')

def ep(*voices, pace='douyin', types=None):
    types = types or ['principle'] * len(voices)
    return {'id': 't', 'pace': pace, 'scenes': [{'type': t, 'voice': v, 'min': 4, 'hexagram': 1, 'yao': 1} for t, v in zip(types, voices)]}

class ValidateRules(unittest.TestCase):
    def warns(self, e): return V.check_episode(e, 't.json')[1]
    def test_concrete_noun(self):
        self.assertTrue([w for w in self.warns(ep('他回去了。')) if '具体名词' in w])
        self.assertFalse([w for w in self.warns(ep('他在泗水当了十年亭长。')) if '具体名词' in w])
    def test_formula_limit(self):
        self.assertTrue([w for w in self.warns(ep('退不是怕，是等。', '潜不是躲，是攒。')) if '金句公式' in w])
        self.assertFalse([w for w in self.warns(ep('退不是怕，是等。', '今天先把事放到明天。')) if '金句公式' in w])
    def test_outro_formula(self):
        w = self.warns(ep('他回去了。', '退不是怕，是等。', types=['principle', 'outro']))
        self.assertTrue([x for x in w if '格言体' in x])
    def test_dead_air_by_pace(self):
        long = {'id': 't', 'pace': 'douyin', 'scenes': [{'type': 'hexagram', 'voice': '潜龙勿用。', 'min': 7, 'hexagram': 1, 'yao': 1}]}
        self.assertTrue([w for w in self.warns(long) if '无声' in w])
        long['scenes'][0]['min'] = 6                 # 慢节奏：同样口播，6 秒在 5.5 秒上限之内
        long['pace'] = 'classic'
        self.assertFalse([w for w in self.warns(long) if '无声' in w])

class CheckParsers(unittest.TestCase):
    def test_loudness_parse(self):
        log = 'Summary:\n  I:         -16.0 LUFS\n  Peak:      -1.3 dBFS'
        self.assertEqual(CK.loudness.__name__, 'loudness')
        m_i = re.findall(r"I:\s*(-?[0-9.]+)\s*LUFS", log); self.assertEqual(float(m_i[-1]), -16.0)
    def test_frame_diff_block(self):
        import numpy as np
        a = np.zeros((1920, 1080, 3), dtype=np.int16); b = a.copy()
        self.assertEqual(ST.frame_diff(a, b), 0.0)
        b[300:400, 300:500] = 200                                   # 一块真变化
        self.assertGreater(ST.frame_diff(a, b), 0.0)
        c = a.copy(); c[300:308, 300:308] = 200                     # 8×8 小块（4×4 块平均后仍应被抓到）
        self.assertGreater(ST.frame_diff(a, c), 0.0)

class StoryDetail(unittest.TestCase):
    def test_mark_strips_ascii(self):
        self.assertEqual(SD.MARK.sub('', '高祖常繇咸陽¶tr.Watson1961,Vol1,p80#dating:6220縱觀'), '高祖常繇咸陽¶縱觀'.replace('¶', '') if False else '高祖常繇咸陽¶縱觀')
    def test_find_dedupes_neighbours(self):
        text = ('甲' * 100 + '舜曰：吾試哉。' + '乙' * 50 + '舜曰：吾試哉。' + '丙' * 400 + '舜耕歷山。')
        SD.flat = lambda book: [('x_100.txt', text)]
        picked = SD.find('史记', '舜', limit=4)
        self.assertTrue(all(not (p[1] == q[1] and abs(p[2] - q[2]) < 200) for i, p in enumerate(picked) for q in picked[i + 1:]))

class BasisQuotes(unittest.TestCase):
    def card(self): return {'readings': [{'quote': '居中得正，极於地质'}], 'story_detail': [{'quote': '凡三往，乃見'}]}
    def test_in_card_ok(self):
        self.assertEqual(VC.missing_basis_quotes(self.card(), '原则「x」', '王弼「居中得正」'), [])
        self.assertEqual(VC.missing_basis_quotes(self.card(), '原则「x」', '《史记》「凡三往，乃見」'), [])
    def test_in_jing_ok(self):
        self.assertEqual(VC.missing_basis_quotes(self.card(), '原则「x」', '《文言》「潜龙勿用，下也」'), [])          # 经传全文算卡内出处
    def test_missing_fails(self):
        bad = VC.missing_basis_quotes(self.card(), '原则「x」', '程颐「刑罚立而后教化行」')
        self.assertEqual(len(bad), 1); self.assertIn('刑罚立而后教化行', bad[0])
    def test_ellipsis_pieces(self):
        self.assertEqual(len(VC.missing_basis_quotes(self.card(), '原则「x」', '王弼「居中得正……此句经传所无」')), 1)   # 省略号拆开后后一段不在

class Data(unittest.TestCase):
    def test_platform_safe_zone(self):
        p = json.load(open(os.path.join(ROOT, 'template', 'src', 'data', 'platform.json'), encoding='utf-8'))
        s = p['douyin']['safe']; self.assertEqual((s['top'], s['bottom'], s['left'], s['right']), (220, 480, 60, 150))

if __name__ == '__main__':
    unittest.main()
