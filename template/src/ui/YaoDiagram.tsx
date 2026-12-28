import React from 'react';
import { interpolate, useCurrentFrame } from 'remotion';
import { C } from '../theme';
import { YAO_POS } from '../data/relations';

// 二维卦象图：标尺、关系线、错综对照、上下卦分解都基于它，像素位置统一，保证全季示意图一致。
// 颜色与 3D 爻一致（阳金、阴墨漆）。

export type YaoDiagramProps = {
  lines: readonly (0 | 1)[];
  x: number;                 // 左上角
  y: number;
  width?: number;            // 一根阳爻的长度
  gap?: number;              // 爻间距
  thick?: number;            // 爻厚
  highlight?: number;        // 高亮第几爻（0 起）
  grow?: number;             // 0..1，自下而上生长
  opacity?: number;
};

const EASE = (t: number) => 1 - Math.pow(1 - Math.min(1, Math.max(0, t)), 3);

export const YaoDiagram: React.FC<YaoDiagramProps> = ({ lines, x, y, width = 560, gap = 118, thick = 34, highlight, grow = 1, opacity = 1 }) => {
  const n = lines.length;
  return (
    <g transform={`translate(${x}, ${y})`} opacity={opacity}>
      {lines.map((yang, i) => {
        // 行号：数组第 0 项是最下面一爻
        const row = n - 1 - i;
        const g = EASE(grow * n - i);
        const focused = highlight === undefined || highlight === i;
        const o = (focused ? 1 : 0.28) * g;
        const cy = row * gap;
        const fill = yang ? C.gold : C.lacquer;
        const w = yang ? width : width * 0.42;
        if (yang) {
          return <rect key={i} x={-w / 2} y={cy - thick / 2} width={w * g} height={thick} rx={4} fill={fill} opacity={o} transform={`translate(${(width - w * g) / 2}, 0)`} />;
        }
        const side = width / 2 - width * 0.03;
        return (
          <g key={i} opacity={o}>
            <rect x={-side} y={cy - thick / 2} width={w * g} height={thick} rx={4} fill={fill} />
            <rect x={side - w * g} y={cy - thick / 2} width={w * g} height={thick} rx={4} fill={fill} />
          </g>
        );
      })}
    </g>
  );
};

// 爻在图中的纵坐标（相对 YaoDiagram 的 y）
export const yaoRowY = (count: number, i: number, gap: number) => (count - 1 - i) * gap;

export const YaoLabel: React.FC<{ x: number; y: number; text: string; size?: number; color?: string; anchor?: 'start' | 'middle' | 'end'; opacity?: number }> =
  ({ x, y, text, size = 30, color = C.inkSoft, anchor = 'middle', opacity = 1 }) => (
    <text x={x} y={y} fontSize={size} fill={color} textAnchor={anchor} fontFamily='"Noto Serif SC", "SimSun", serif' opacity={opacity}>{text}</text>
  );

// 爻题（初九、六二……）：按阴阳自动生成，与数据表同一规则
export const posName = (lines: readonly (0 | 1)[], i: number) => {
  const pos = YAO_POS[i]; const yang = lines[i] === 1;
  return pos === '初' || pos === '上' ? `${pos}${yang ? '九' : '六'}` : `${yang ? '九' : '六'}${pos}`;
};

export const useBreath = (amp = 0.012, speed = 0.04) => {
  const frame = useCurrentFrame();
  return interpolate(Math.sin(frame * speed), [-1, 1], [1 - amp, 1 + amp]);
};
