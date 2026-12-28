import React from 'react';
import { interpolate, useCurrentFrame } from 'remotion';
import { C, W } from '../theme';
import { getHexagram } from '../data/hexagrams';
import { TRIGRAMS } from '../data/trigrams';
import { cuoOf, zongOf, isDangwei, isZhong, yingOf, chengOf, YAO_POS } from '../data/relations';
import { YaoDiagram, YaoLabel, posName } from './YaoDiagram';
import { hasYao, type Scene } from '../types';
import { CLAMP } from './Paper';

const FONT = '"KaiTi", "楷体", "STKaiti", "Noto Serif SC", "SimSun", serif';
const GAP = 104;                 // 二维图的爻间距（像素），全季统一
const TOP = 130;                 // 最上面一爻的纵坐标
const CX = W / 2;
const SVG_H = 1000;
const IN = 90;                   // 画框内沿，所有文字不得越过

const Frame: React.FC<{ children: React.ReactNode }> = ({ children }) => (
  <svg width={W} height={SVG_H} viewBox={`0 0 ${W} ${SVG_H}`} style={{ position: 'absolute', left: 0, top: 0 }}>
    {children}
  </svg>
);

// 缓慢呼吸缩放：示意图没有三维运动，靠它避免整幅画面静止
const useScale = (cy = TOP + 2.5 * GAP) => {
  const f = useCurrentFrame();
  // 前八十帧缓慢放大到 1.04 后封顶，再叠加轻微摆动：不越界，也不会让画面静止
  const s = 1 + Math.min(f, 80) * 0.0005 + 0.003 * Math.sin(f * 0.06);
  return `translate(${CX}, ${cy}) scale(${s}) translate(${-CX}, ${-cy})`;
};
const triOf = (ls: readonly (0 | 1)[]) => Object.values(TRIGRAMS).find((x) => x.lines.join('') === ls.join(''))!;

/* ---------- 上下卦分解：上下两半先拉开、各标「震下」「坎上」，再合拢成一卦 ---------- */
export const TrigramsView: React.FC<{ scene: Extract<Scene, { type: 'trigrams' }> }> = ({ scene }) => {
  const f = useCurrentFrame();
  const h = getHexagram(scene.hexagram);
  const sep = (1 - interpolate(f, [60, 100], [0, 1], CLAMP)) * 120;    // 两半的间距，随时间合拢
  const lower = h.lines.slice(0, 3) as (0 | 1)[]; const upper = h.lines.slice(3) as (0 | 1)[];
  const lo = triOf(lower); const up = triOf(upper);
  const lab = 1 - interpolate(f, [70, 96], [0, 1], CLAMP);
  const merged = interpolate(f, [100, 116], [0, 1], CLAMP);
  return (
    <Frame>
      <g transform={useScale()}>
        {/* 上卦：占第 1–3 爻的位置，整体上移 sep */}
        <YaoDiagram lines={upper} x={CX} y={TOP - sep} width={440} gap={GAP} grow={interpolate(f, [4, 26], [0, 1], CLAMP)} />
        {/* 下卦：占第 4–6 爻的位置，整体下移 sep */}
        <YaoDiagram lines={lower} x={CX} y={TOP + 3 * GAP + sep} width={440} gap={GAP} grow={interpolate(f, [14, 36], [0, 1], CLAMP)} />
        <YaoLabel x={CX - 440 / 2 - 30} y={TOP - sep + GAP + 12} text={`${up.nature}上`} size={44} color={C.ink} anchor="end" opacity={lab} />
        <YaoLabel x={CX - 440 / 2 - 30} y={TOP + 3 * GAP + sep + GAP + 12} text={`${lo.nature}下`} size={44} color={C.ink} anchor="end" opacity={lab} />
        <YaoLabel x={CX + 440 / 2 + 30} y={TOP - sep + GAP + 12} text={up.name} size={34} color={C.cinnabar} opacity={lab} />
        <YaoLabel x={CX + 440 / 2 + 30} y={TOP + 3 * GAP + sep + GAP + 12} text={lo.name} size={34} color={C.cinnabar} opacity={lab} />
        <YaoLabel x={CX} y={TOP + 6 * GAP + 70} text={`${lo.nature}下${up.nature}上 · ${h.title}`} size={40} color={C.ink} opacity={merged} />
      </g>
    </Frame>
  );
};

/* ---------- 爻位标尺：左列位，右列爻题，爻题下方小字标当位、得中 ---------- */
export const RulerView: React.FC<{ scene: Extract<Scene, { type: 'ruler' }> }> = ({ scene }) => {
  const f = useCurrentFrame();
  const h = getHexagram(scene.hexagram);
  const k = hasYao(scene) ? scene.yao : undefined;
  return (
    <Frame>
      <g transform={useScale()}>
        <YaoDiagram lines={h.lines} x={CX} y={TOP} gap={GAP} width={400} grow={interpolate(f, [0, 24], [0, 1], CLAMP)} highlight={k !== undefined ? k - 1 : undefined} />
        {h.lines.map((_, i) => {
          const row = 5 - i; const y = TOP + row * GAP + 12;
          const o = interpolate(f, [22 + row * 4, 34 + row * 4], [0, 1], CLAMP);
          const dw = isDangwei(h, i);
          const mark = `${dw ? '当位' : '不当位'}${isZhong(i + 1) ? (dw ? '·中正' : '·得中') : ''}`;
          return (
            <g key={i} opacity={o}>
              <YaoLabel x={CX - 300} y={y} text={YAO_POS[i]} size={40} color={C.inkSoft} />
              <YaoLabel x={CX + 300} y={y - 8} text={posName(h.lines, i)} size={38} color={C.cinnabar} />
              <YaoLabel x={CX + 300} y={y + 26} text={mark} size={24} color={dw ? C.goldDark : C.inkSoft} />
            </g>
          );
        })}
        <YaoLabel x={CX} y={TOP + 6 * GAP + 60} text="阳爻居初、三、五位为当位；二、五两爻为得中" size={28} color={C.inkSoft} opacity={interpolate(f, [46, 58], [0, 1], CLAMP)} />
      </g>
    </Frame>
  );
};

/* ---------- 爻关系线：右侧画应线；承、乘列成图例 ---------- */
export const RelationsView: React.FC<{ scene: Extract<Scene, { type: 'relations' }> }> = ({ scene }) => {
  const f = useCurrentFrame();
  const h = getHexagram(scene.hexagram);
  const k = hasYao(scene) ? scene.yao : undefined;
  const ying = yingOf(h); const cc = chengOf(h);
  const bx = CX - 110;                     // 卦象中心
  const x0 = bx + 190; const x1 = bx + 290; // 应线起止与弧顶
  return (
    <Frame>
      <g transform={useScale()}>
        <YaoDiagram lines={h.lines} x={bx} y={TOP} gap={GAP} width={320} grow={interpolate(f, [0, 24], [0, 1], CLAMP)} highlight={k !== undefined ? k - 1 : undefined} />
        {ying.map((r, j) => {
          const p = interpolate(f, [26 + j * 8, 50 + j * 8], [0, 1], CLAMP);
          const ya = TOP + (6 - r.a) * GAP; const yb = TOP + (6 - r.b) * GAP;
          const col = r.kind === '应' ? C.cinnabar : C.inkSoft;
          return (
            <g key={j}>
              <path d={`M${x0},${ya} Q${x1},${(ya + yb) / 2} ${x0},${yb}`} fill="none" stroke={col} strokeWidth={3} opacity={p}
                strokeDasharray={r.kind === '应' ? undefined : '8 8'} />
              <YaoLabel x={x1 + 14} y={(ya + yb) / 2 + 10} text={`${YAO_POS[r.a - 1]}${YAO_POS[r.b - 1]}${r.kind}`} size={28} color={col} anchor="start" opacity={p} />
            </g>
          );
        })}
        {/* 左侧：位 */}
        {h.lines.map((_, i) => (
          <YaoLabel key={i} x={bx - 260} y={TOP + (5 - i) * GAP + 12} text={YAO_POS[i]} size={34} color={C.inkSoft} opacity={interpolate(f, [20, 32], [0, 1], CLAMP)} />
        ))}
        {/* 图例：承、乘 */}
        {cc.length === 0 && (
          <YaoLabel x={CX} y={TOP + 6 * GAP + 60} text="这一卦没有相邻的阴阳爻，无承无乘" size={28} color={C.inkSoft} opacity={interpolate(f, [56, 68], [0, 1], CLAMP)} />
        )}
        {cc.map((c, j) => (
          <YaoLabel key={j} x={IN} y={TOP + 6 * GAP + 44 + j * 38}
            text={`${c.kind}：第${YAO_POS[c.yin - 1]}爻（阴）在${c.kind === '乘' ? '上' : '下'}，${c.kind === '乘' ? '乘' : '承'}第${YAO_POS[c.yang - 1]}爻（阳）`}
            size={28} color={C.goldDark} anchor="start" opacity={interpolate(f, [54 + j * 6, 66 + j * 6], [0, 1], CLAMP)} />
        ))}
        <YaoLabel x={IN} y={TOP + 6 * GAP + 44 + Math.max(cc.length, 1) * 38 + 6} text="初四、二五、三上，一阴一阳为有应；阴在阳上为乘，阳上阴下为承" size={24} color={C.inkSoft} anchor="start" opacity={interpolate(f, [64, 76], [0, 1], CLAMP)} />
      </g>
    </Frame>
  );
};

/* ---------- 错综对照：错卦 · 本卦 · 综卦 并列 ---------- */
export const CuoZongView: React.FC<{ scene: Extract<Scene, { type: 'cuozong' }> }> = ({ scene }) => {
  const f = useCurrentFrame();
  const n = getHexagram(scene.hexagram).num; const a = cuoOf(n); const b = zongOf(n);
  const hs = [[a, '錯卦', -330, 16], [n, '本卦', 0, 0], [b, '綜卦', 330, 30]] as const;
  const g = 62;
  return (
    <Frame>
      <g transform={useScale(TOP + 40 + 2.5 * g)}>
        {hs.map(([num, label, dx, delay]) => {
          const h = getHexagram(num);
          return (
            <g key={label} opacity={dx === 0 ? 1 : interpolate(f, [delay, delay + 14], [0, 1], CLAMP)}>
              <YaoDiagram lines={h.lines} x={CX + dx} y={TOP + 40} width={200} gap={g} thick={20} grow={interpolate(f, [delay, delay + 24], [0, 1], CLAMP)} />
              <text x={CX + dx} y={TOP - 20} fontSize={28} fill={C.cinnabar} textAnchor="middle" fontFamily={FONT}>{label}</text>
              <text x={CX + dx} y={TOP + 40 + 5 * g + 90} fontSize={52} fill={C.ink} textAnchor="middle" fontFamily={FONT}>{h.name}</text>
              <YaoLabel x={CX + dx} y={TOP + 40 + 5 * g + 130} text={h.title} size={24} color={C.goldDark} />
            </g>
          );
        })}
        <YaoLabel x={CX} y={TOP + 40 + 5 * g + 200} text="错卦：六爻阴阳全变　综卦：整卦倒过来" size={28} color={C.inkSoft} opacity={interpolate(f, [46, 58], [0, 1], CLAMP)} />
      </g>
    </Frame>
  );
};
