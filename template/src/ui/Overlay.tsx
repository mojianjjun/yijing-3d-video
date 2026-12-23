import React from 'react';
import { interpolate, spring, useCurrentFrame, useVideoConfig } from 'remotion';
import { C, FONT_BODY, FONT_TITLE } from '../theme';
import { getHexagram } from '../data/hexagrams';
import type { Overlay as OverlaySpec, Scene, TagPos } from '../types';
import { CLAMP, Seal, useRise, VText } from './Paper';

const TAG_POS: Record<TagPos, React.CSSProperties> = {
  tl: { left: 104, top: 118 },
  tr: { right: 104, top: 118 },
  bl: { left: 104, bottom: 118 },
  br: { right: 104, bottom: 118 },
};

// 文字层：所有场景共用一套版式，由 overlay 字段驱动
export const OverlayView: React.FC<{ overlay: OverlaySpec; scene: Scene }> = ({ overlay, scene }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const isQuote = scene.type === 'quote';
  const isMorph = scene.type === 'morph';
  const vertical = Boolean(overlay.vertical);

  const rTag = useRise(26);
  const r1 = useRise(8);
  const r2 = useRise(16);
  const r3 = useRise(34);
  const r4 = useRise(overlay.noteAfter ?? 52);
  const stamp = spring({ frame: frame - 50, fps, config: { damping: 12, stiffness: 140 } });

  const morphAt = isMorph ? (scene.morphAt ?? 48) : 0;
  const show = isMorph ? interpolate(frame, [morphAt + 30, morphAt + 46], [0, 1], CLAMP) : 0;
  const from = isMorph ? getHexagram(scene.from) : undefined;
  const to = isMorph ? getHexagram(scene.to) : undefined;

  const titleSize = overlay.titleSize ?? (vertical ? 236 : isQuote ? 176 : 210);
  const hasKicker = Boolean(overlay.kicker);

  return (
    <>
      {overlay.tag && (
        <VText
          text={overlay.tag}
          size={34}
          color={isMorph ? C.cinnabar : C.goldDark}
          spacing={10}
          style={{ position: 'absolute', ...TAG_POS[overlay.tagPos ?? 'tr'], ...rTag }}
        />
      )}
      <div
        style={{
          position: 'absolute',
          left: 0,
          right: 0,
          top: isQuote ? 1070 : vertical ? 1070 : 1100,
          display: 'flex',
          flexDirection: 'column',
          alignItems: 'center',
        }}
      >
        {overlay.kicker && (
          <div style={{ fontFamily: FONT_BODY, fontSize: 34, color: C.cinnabar, letterSpacing: 10, ...r1 }}>
            {overlay.kicker}
          </div>
        )}
        {overlay.title && vertical && (
          <VText text={overlay.title} size={titleSize} color={C.ink} spacing={14} style={r2} />
        )}
        {vertical && overlay.title && (
          <div
            style={{
              marginTop: 26,
              width: 180,
              height: 2,
              background: C.goldDark,
              transformOrigin: 'center',
              ...r3,
            }}
          />
        )}
        {overlay.title && !vertical && (
          <div
            style={{
              fontFamily: FONT_TITLE,
              fontSize: titleSize,
              lineHeight: 1.05,
              color: C.ink,
              marginTop: hasKicker ? 6 : 0,
              letterSpacing: titleSize >= 150 ? 10 : 0,
              ...r2,
            }}
          >
            {overlay.title}
          </div>
        )}
        {overlay.subtitle && !vertical && (
          <div
            style={{
              fontFamily: FONT_TITLE,
              fontSize: isQuote ? 78 : 64,
              color: C.goldDark,
              letterSpacing: isQuote ? 16 : 14,
              marginTop: isQuote ? 14 : 4,
              ...r3,
            }}
          >
            {overlay.subtitle}
          </div>
        )}
        {overlay.note && (
          <div
            style={{
              fontFamily: FONT_BODY,
              fontSize: vertical ? 42 : isQuote ? 34 : 40,
              color: C.inkSoft,
              letterSpacing: vertical ? 12 : isQuote ? 6 : 8,
              marginTop: vertical ? 22 : isQuote ? 26 : 18,
              ...r4,
            }}
          >
            {overlay.note}
          </div>
        )}
        {isMorph && from && to && (
          <>
            <div
              style={{
                opacity: show,
                transform: `translateY(${(1 - show) * 24}px)`,
                marginTop: 22,
                display: 'flex',
                alignItems: 'baseline',
                gap: 22,
              }}
            >
              <span style={{ fontFamily: FONT_TITLE, fontSize: 110, color: C.cinnabar, lineHeight: 1 }}>
                {from.name}
              </span>
              <span style={{ fontFamily: FONT_TITLE, fontSize: 60, color: C.inkSoft }}>→</span>
              <span style={{ fontFamily: FONT_TITLE, fontSize: 110, color: C.cinnabar, lineHeight: 1 }}>
                {to.name}
              </span>
            </div>
            <div
              style={{
                fontFamily: FONT_TITLE,
                fontSize: 46,
                color: C.goldDark,
                letterSpacing: 14,
                marginTop: 10,
                opacity: show,
              }}
            >
              {to.title}
            </div>
          </>
        )}
        {overlay.stamp && <Seal text="易經" size={96} style={{ right: 230, top: 330 }} stamp={stamp} />}
      </div>
    </>
  );
};
