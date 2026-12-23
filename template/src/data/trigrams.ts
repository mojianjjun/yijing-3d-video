export type TrigramKey = 'qian' | 'dui' | 'li' | 'zhen' | 'xun' | 'kan' | 'gen' | 'kun';

export type Trigram = {
  key: TrigramKey;
  name: string;
  symbol: string;
  nature: string;
  // 初爻 → 上爻，1 = 阳，0 = 阴
  lines: readonly [0 | 1, 0 | 1, 0 | 1];
};

export const TRIGRAMS: Record<TrigramKey, Trigram> = {
  qian: { key: 'qian', name: '乾', symbol: '☰', nature: '天', lines: [1, 1, 1] },
  dui: { key: 'dui', name: '兌', symbol: '☱', nature: '澤', lines: [1, 1, 0] },
  li: { key: 'li', name: '離', symbol: '☲', nature: '火', lines: [1, 0, 1] },
  zhen: { key: 'zhen', name: '震', symbol: '☳', nature: '雷', lines: [1, 0, 0] },
  xun: { key: 'xun', name: '巽', symbol: '☴', nature: '風', lines: [0, 1, 1] },
  kan: { key: 'kan', name: '坎', symbol: '☵', nature: '水', lines: [0, 1, 0] },
  gen: { key: 'gen', name: '艮', symbol: '☶', nature: '山', lines: [0, 0, 1] },
  kun: { key: 'kun', name: '坤', symbol: '☷', nature: '地', lines: [0, 0, 0] },
};

// 先天八卦：从正上方起顺时针（乾南、巽西南、坎西、艮西北、坤北、震东北、离东、兑东南）
// 相对的两卦互为阴阳（乾↔坤、兑↔艮、离↔坎、震↔巽）
export const XIAN_TIAN_ORDER: readonly TrigramKey[] = ['qian', 'xun', 'kan', 'gen', 'kun', 'zhen', 'li', 'dui'];
