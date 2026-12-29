import React from 'react';
import { AbsoluteFill, Easing, interpolate, useCurrentFrame } from 'remotion';
import { C, FONT_TITLE, NOISE } from '../theme';

export const CLAMP = {
  extrapolateLeft: 'clamp',
  extrapolateRight: 'clamp',
} as const;

// 宣纸底 + 轻微晕染。纸纹每两帧挪 1 像素：低对比度的颗粒缓慢流动，纯文字场景也不会死板
export const Paper: React.FC = () => {
  const frame = useCurrentFrame();
  const g = Math.floor(frame / 2) % 320;
  return (
  <AbsoluteFill style={{ backgroundColor: C.paper, backgroundImage: NOISE, backgroundPosition: `${g}px ${Math.floor(g / 2) % 320}px` }}>
    <AbsoluteFill
      style={{
        background:
          'radial-gradient(ellipse at 50% 38%, rgba(255,252,245,0.6) 0%, rgba(139,105,60,0.18) 100%)',
      }}
    />
  </AbsoluteFill>
  );
};

// 朱砂印章；stamp 传入 0..1 的弹簧进度即为「盖章」动画
export const Seal: React.FC<{
  text: string;
  size?: number;
  style?: React.CSSProperties;
  stamp?: number;
}> = ({ text, size = 76, style, stamp }) => {
  const s = stamp === undefined ? 1 : interpolate(stamp, [0, 1], [1.9, 1]);
  const o = stamp === undefined ? 1 : interpolate(stamp, [0, 0.55, 1], [0, 0.92, 1], CLAMP);
  return (
    <div
      style={{
        position: 'absolute',
        width: size,
        height: size,
        background: C.cinnabar,
        color: '#F7EEDD',
        fontFamily: FONT_TITLE,
        fontSize: size * 0.4,
        lineHeight: 1.05,
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'center',
        writingMode: 'vertical-rl',
        borderRadius: 6,
        boxShadow: `inset 0 0 0 3px rgba(247,238,221,0.85), inset 0 0 0 5px ${C.cinnabar}`,
        transform: `rotate(-4deg) scale(${s})`,
        opacity: o,
        ...style,
      }}
    >
      {text}
    </div>
  );
};

// 双线边框 + 右下角落款印章
export const Frame: React.FC<{ sealText?: string; sealStyle?: React.CSSProperties }> = ({ sealText = '易經', sealStyle }) => (
  <>
    <div
      style={{
        position: 'absolute',
        left: 40,
        top: 40,
        right: 40,
        bottom: 40,
        border: `2px solid ${C.goldDark}`,
        opacity: 0.7,
        borderRadius: 4,
      }}
    />
    <div
      style={{
        position: 'absolute',
        left: 52,
        top: 52,
        right: 52,
        bottom: 52,
        border: `1px solid ${C.goldDark}`,
        opacity: 0.45,
      }}
    />
    <Seal text={sealText} style={sealStyle ?? { right: 72, bottom: 74 }} />
  </>
);

// 竖排文字
export const VText: React.FC<{
  text: string;
  size: number;
  color?: string;
  font?: string;
  spacing?: number;
  style?: React.CSSProperties;
}> = ({ text, size, color = C.ink, font = FONT_TITLE, spacing = 6, style }) => (
  <div
    style={{
      writingMode: 'vertical-rl',
      fontFamily: font,
      fontSize: size,
      color,
      letterSpacing: spacing,
      lineHeight: 1.1,
      ...style,
    }}
  >
    {text}
  </div>
);

// 淡入 + 上浮
export const useRise = (delay: number, dur = 14, dy = 28): React.CSSProperties => {
  const frame = useCurrentFrame();
  const p = interpolate(frame, [delay, delay + dur], [0, 1], CLAMP);
  const e = Easing.out(Easing.cubic)(p);
  return { opacity: e, transform: `translateY(${(1 - e) * dy}px)` };
};

// 场景切换时的宣纸闪白（放在场景边界上，遮住 3D 内容切换）
export const PaperFlash: React.FC<{ at: number }> = ({ at }) => {
  const frame = useCurrentFrame();
  const o = interpolate(frame, [at - 9, at, at + 9], [0, 1, 0], CLAMP);
  return <AbsoluteFill style={{ backgroundColor: C.paper, opacity: o, pointerEvents: 'none' }} />;
};
