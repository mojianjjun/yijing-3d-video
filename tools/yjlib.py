"""易经技能的公共工具：文本归一化（繁转简、异体归并、去标点）。

build_cards.py 与 verify_cards.py 共用这一份，保证「定位材料包」和「回查引文」用的是同一套规则。
改规则只改这里。"""
import re
import os, subprocess, sys

def load_opencc():
    try:
        import opencc
    except ImportError:
        subprocess.run([sys.executable, '-m', 'pip', 'install', '-q', 'opencc-python-reimplemented'], check=True)
        import opencc
    return opencc

cc = load_opencc()
t2s = cc.OpenCC('t2s').convert
s2t = cc.OpenCC('s2t').convert

# 刻本异体字：OpenCC 不认，定位前统一归并（书文和搜索键都过一遍）
VARIANT = str.maketrans({'濳': '潜', '隂': '阴', '徳': '德', '羣': '群', '卽': '即', '眀': '明', '乗': '乘', '凢': '凡', '亊': '事',
                    '磐': '盘',   # 本义、尚氏学写「盘桓」，数据表用「磐」
                    '闚': '窥'})  # 正义、程传、集注写「闚观」，数据表用「窥」
VARIANT_ID = str(sorted(VARIANT.items()))     # 归并规则变了，按它建的缓存必须作废
PUNCT = '，。、；：「」『』“”‘’（）()？！?·《》/＿-[]【】：:，．,;:�'

def strip(s: str) -> str:
    """去掉标点和空白（不做繁简转换）。"""
    return re.sub(r'[\s，。、；：「」『』“”"\'（）()？！?·《》/＿\-\[\]【】：:‘’]', '', s)

def norm(s: str) -> str:
    """转简体 + 去标点空白 + 异体归并。比对引文、搜索书文都用它。"""
    return strip(t2s(s)).translate(VARIANT)

# 繁体里本来就有、转过去会变字但不算简体的字
BOTH = set('后于里系表台云谷斗面松征复几划代号国')
def is_simp(ch: str) -> bool:
    """一个字转成繁体后变了字形才算简体；不手打字表，手打会把繁简同形的字误判。"""
    return ch not in BOTH and s2t(ch) != ch
