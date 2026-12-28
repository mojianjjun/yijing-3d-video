// 爻位关系：全部是纯函数，输入卦序或六爻，输出确定结果。供标尺、关系线、错综对照和爻卡使用。
import { HEXAGRAMS, getHexagram } from './hexagrams';
import type { Hexagram } from './hexagrams';

export const YAO_POS = ['初', '二', '三', '四', '五', '上'];

const byLines = new Map(HEXAGRAMS.map((h) => [h.lines.join(''), h.num]));

// 错卦：六爻阴阳全变；综卦：六爻倒序（乾坤等八纯卦的综卦是自身）
export const cuoOf = (n: number): number => {
  const h = getHexagram(n);
  return byLines.get(h.lines.map((x) => (x ? 0 : 1)).join('')) ?? n;
};
export const zongOf = (n: number): number => {
  const h = getHexagram(n);
  return byLines.get([...h.lines].reverse().join('')) ?? n;
};

// 当位：阳爻在初、三、五（奇数位），阴爻在二、四、上（偶数位）
export const isDangwei = (h: Hexagram, k: number): boolean => h.lines[k - 1] === ((k % 2 === 1) ? 1 : 0);
// 中：二、五两爻
export const isZhong = (k: number): boolean => k === 2 || k === 5;
// 正：当位；中正：既中又当位
export const isZhongzheng = (h: Hexagram, k: number): boolean => isZhong(k) && isDangwei(h, k);

export type Relation = { a: number; b: number; kind: '应' | '不应' };
// 相应：初四、二五、三上两两相对，一阴一阳为「有应」，同阴同阳为「无应」
export const yingOf = (h: Hexagram): Relation[] =>
  [1, 2, 3].map((a) => ({ a, b: a + 3, kind: h.lines[a - 1] !== h.lines[a + 2] ? '应' : '不应' }));

export type ChengCheng = { yin: number; yang: number; kind: '乘' | '承' };
// 乘：阴爻紧挨在阳爻之上（乘刚）；承：阴爻紧挨在阳爻之下
export const chengOf = (h: Hexagram): ChengCheng[] => {
  const out: ChengCheng[] = [];
  for (let k = 1; k < 6; k++) {
    const lo = h.lines[k - 1]; const hi = h.lines[k];
    if (lo === 1 && hi === 0) out.push({ yin: k + 1, yang: k, kind: '乘' });
    if (lo === 0 && hi === 1) out.push({ yin: k, yang: k + 1, kind: '承' });
  }
  return out;
};

// 某一爻的全部关系描述，供爻卡与标尺标注
export const yaoRelations = (n: number, k: number): string[] => {
  const h = getHexagram(n);
  const out: string[] = [];
  out.push(isDangwei(h, k) ? '当位' : '不当位');
  if (isZhong(k)) out.push(isDangwei(h, k) ? '中正' : '得中');
  const y = yingOf(h).find((r) => r.a === k || r.b === k);
  if (y) out.push(`与第${YAO_POS[(y.a === k ? y.b : y.a) - 1]}爻${y.kind === '应' ? '有应' : '无应'}`);
  for (const c of chengOf(h)) {
    if (c.yin === k) out.push(`乘刚（在第 ${c.yang} 爻之上）`);
    if (c.yang === k) out.push(`被乘（第 ${c.yin} 爻乘之）`);
  }
  return out;
};

// 变爻：第 k 爻变后是哪一卦
export const changeYao = (n: number, k: number): number => {
  const h = getHexagram(n);
  const lines = h.lines.map((x, i) => (i === k - 1 ? (x ? 0 : 1) : x));
  return byLines.get(lines.join('')) ?? n;
};
