import React from 'react';
import { interpolate, useCurrentFrame } from 'remotion';
import { C, FONT_BODY, W } from '../theme';

const PUNCT = /[，。、；：？！,.;:?!]/;

// 按标点把一句话切成字幕块，单块不超过 max 字；标点留在块尾
export const splitCaption = (text: string, max = 16): string[] => {
  const parts = text
    .replace(/([，。、；：？！,.;:?!])/g, '$1|')
    .split('|')
    .map((s) => s.trim())
    .filter((s) => s.length > 0);
  const out: string[] = [];
  for (const p of parts) {
    const marks = p.slice(p.search(PUNCT) === -1 ? p.length : p.search(/[，。、；：？！,.;:?!]/)).replace(/[^，。、；：？！,.;:?!]/g, '');
    const body = p.replace(/[，。、；：？！,.;:?!]/g, '');
    if (!body) continue;
    if (body.length <= max) {
      out.push(body + marks);
      continue;
    }
    for (let i = 0; i < body.length; i += max) {
      out.push(body.slice(i, i + max) + (i + max >= body.length ? marks : ''));
    }
  }
  return out;
};

// 逐句字幕：在配音时长内均匀切换，简体，屏底部
export const Caption: React.FC<{ text: string; durationInFrames: number; top?: number; shift?: number }> = ({ text, durationInFrames, top = 1726, shift = 0 }) => {
  const frame = useCurrentFrame();
  const chunks = splitCaption(text);
  if (chunks.length === 0) return null;
  const per = Math.max(1, Math.floor(durationInFrames / chunks.length));
  const idx = Math.min(chunks.length - 1, Math.floor(frame / per));
  const local = frame - idx * per;
  const opacity =
    per > 10
      ? interpolate(local, [0, 5, per - 5, per], [0, 1, 1, 0], { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' })
      : 1;
  return (
    <div
      style={{
        position: 'absolute',
        left: shift,               // 内容列中心对齐安全区中心
        width: W,
        top, // 由版式决定：抖音版落在安全区内的字幕带，慢节奏版在页面下方
        display: 'flex',
        justifyContent: 'center',
        opacity,
      }}
    >
      <div
        style={{
          fontFamily: FONT_BODY,
          fontSize: 46,
          lineHeight: 1.3,
          color: C.ink,
          letterSpacing: 3,
          padding: '10px 34px',
          borderRadius: 8,
          backgroundColor: 'rgba(251, 246, 234, 0.82)',
          border: '1px solid rgba(138, 109, 42, 0.28)',
          whiteSpace: 'nowrap',
        }}
      >
        {chunks[idx]}
      </div>
    </div>
  );
};
