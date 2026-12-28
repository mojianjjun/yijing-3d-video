import React from 'react';
import { interpolate, spring, useCurrentFrame, useVideoConfig } from 'remotion';
import { C, FONT_BODY, FONT_SEAL, FONT_TITLE } from '../theme';
import { getHexagram, getYao, HEXAGRAMS, yaoName } from '../data/hexagrams';
import { hasYao, type Overlay as OverlaySpec, type Scene, type TagPos } from '../types';
import { CLAMP, Seal, useRise, VText } from './Paper';

const TAG_POS: Record<TagPos, React.CSSProperties> = {
  tl: { left: 104, top: 118 },
  tr: { right: 104, top: 118 },
  bl: { left: 104, bottom: 118 },
  br: { right: 104, bottom: 118 },
};

// 下一爻：一卦讲完转到下一卦的初爻；六十四卦首尾相接
const nextYao = (hexNum: number, yao: number) => {
  if (yao >= 1 && yao < 6) return { hexNum, yao: yao + 1 };
  return { hexNum: (hexNum % 64) + 1, yao: 1 };
};

// 文字层：所有场景共用一套版式，由 overlay 字段驱动。
// scale 是节奏预设的字号倍率（douyin 为 1.3）
export const OverlayView: React.FC<{ overlay: OverlaySpec; scene: Scene; scale?: number }> = ({ overlay, scene, scale = 1 }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const isQuote = scene.type === 'quote';
  const isOutro = scene.type === 'outro';
  const isBoundary = scene.type === 'boundary';
  const isHook = scene.type === 'hook';
  const isMorph = scene.type === 'morph';
  const isCommentary = scene.type === 'commentary';
  const isStory = scene.type === 'story';
  const vertical = Boolean(overlay.vertical);
  const S = (n: number) => Math.round(n * scale);

  const rTag = useRise(26);
  const r1 = useRise(8);
  const r2 = useRise(isHook ? 4 : 16);
  const r3 = useRise(34);
  const r4 = useRise(isHook ? 30 : (overlay.noteAfter ?? 52));
  const stamp = spring({ frame: frame - 50, fps, config: { damping: 12, stiffness: 140 } });

  const morphAt = isMorph ? (scene.morphAt ?? 48) : 0;
  const show = isMorph ? interpolate(frame, [morphAt + 30, morphAt + 46], [0, 1], CLAMP) : 0;
  const from = isMorph ? getHexagram(scene.from) : undefined;
  const to = isMorph ? getHexagram(scene.to) : undefined;

  // 场景指定了爻：爻题、爻辞默认取自数据表，作者显式写了则以作者为准
  const yao = hasYao(scene) ? getYao(getHexagram(scene.hexagram), scene.yao) : undefined;
  // 没写标题时，爻辞直接当大标题；写了标题，爻辞退为注释
  // 注疏对照卡：爻辞当标题，下面并列各家；史例卡：人名当标题，故事放注释
  const yaoAsTitle = Boolean(yao) && !overlay.title && !isStory;
  const title = isStory ? (overlay.title ?? scene.person) : yaoAsTitle ? yao!.text.replace(/。$/, '') : overlay.title;
  const note = overlay.note ?? (yao && !yaoAsTitle ? yao.text : undefined);
  const kicker = overlay.kicker ?? (yao && hasYao(scene) ? `${getHexagram(scene.hexagram).name} · ${yao.name}` : undefined);
  const tag = overlay.tag ?? (isBoundary ? '邊界' : undefined);
  const defaultTitle = yaoAsTitle ? 120 : vertical ? 236 : isQuote || isOutro ? 176 : isHook ? 132 : 210;
  // 横排标题必须单行：先按节奏放大，再按字数封顶到 850px 宽（留出两侧边框）
  const titleSize = vertical || !title
    ? S(overlay.titleSize ?? defaultTitle)
    : Math.min(S(overlay.titleSize ?? defaultTitle), Math.floor(850 / title.length));
  // 小篆只用在片名（竖排）和卦名上；爻辞、钩子、边界卡等一律楷体，保证可读
  const sealTitle = Boolean(title) && (vertical || HEXAGRAMS.some((h) => h.name === title));
  const titleFont = sealTitle ? FONT_SEAL : FONT_TITLE;

  // 收尾场景自动预告下一爻
  let next: { label: string; text: string } | undefined;
  if (isOutro && hasYao(scene)) {
    const cur = getHexagram(scene.hexagram);
    const n = nextYao(cur.num, scene.yao);
    const nh = getHexagram(n.hexNum);
    next = { label: `下一爻 · ${nh.name} ${yaoName(nh, n.yao)}`, text: getYao(nh, n.yao).text };
  }

  const body = (
    <>
      {tag && (
        <VText
          text={tag}
          size={S(34)}
          color={isMorph || isBoundary ? C.cinnabar : C.goldDark}
          spacing={10}
          style={{ position: 'absolute', ...TAG_POS[overlay.tagPos ?? 'tr'], ...rTag }}
        />
      )}
      <div
        style={{
          position: 'absolute',
          left: 0,
          right: 0,
          top: isQuote || isOutro || vertical || isHook ? 1070 : 1100,
          display: 'flex',
          flexDirection: 'column',
          alignItems: 'center',
        }}
      >
        {isBoundary ? (
          // 边界卡：朱砂细框，提示「这条原则什么时候不适用」
          <div
            style={{
              maxWidth: 880,
              padding: '44px 56px',
              border: `3px solid ${C.cinnabar}`,
              borderRadius: 6,
              background: 'rgba(251, 246, 234, 0.7)',
              display: 'flex',
              flexDirection: 'column',
              alignItems: 'center',
              // 卡片边浮动边缓慢放大：纯文字场景没有 3D 运动，不加会触发成片检查的静止判定
              transform: `translateY(${Math.sin(frame * 0.05) * 9}px) scale(${1 + frame * 0.0016})`,
              ...r2,
            }}
          >
            <div style={{ fontFamily: FONT_BODY, fontSize: S(36), color: C.cinnabar, letterSpacing: 14, marginBottom: 22 }}>
              什麼情況下不適用
            </div>
            {overlay.title && (
              <div style={{ fontFamily: FONT_TITLE, fontSize: Math.min(S(84), Math.floor(740 / overlay.title.length)), lineHeight: 1.25, color: C.ink, textAlign: 'center', whiteSpace: 'nowrap' }}>
                {overlay.title}
              </div>
            )}
            {overlay.note && (
              <div style={{ fontFamily: FONT_BODY, fontSize: S(42), lineHeight: 1.5, color: C.inkSoft, textAlign: 'center', marginTop: 20, ...r4 }}>
                {overlay.note}
              </div>
            )}
          </div>
        ) : (
          <>
            {kicker && (
              <div style={{ fontFamily: FONT_BODY, fontSize: S(34), color: C.cinnabar, letterSpacing: 10, ...r1 }}>
                {kicker}
              </div>
            )}
            {title && vertical && <VText text={title} size={titleSize} color={C.ink} font={titleFont} spacing={14} style={r2} />}
            {vertical && title && (
              <div style={{ marginTop: 26, width: 180, height: 2, background: C.goldDark, transformOrigin: 'center', ...r3 }} />
            )}
            {title && !vertical && (
              <div
                style={{
                  fontFamily: titleFont,
                  fontSize: titleSize,
                  lineHeight: 1.15,
                  color: C.ink,
                  marginTop: kicker ? 6 : 0,
                  letterSpacing: titleSize >= 150 ? 10 : 0,
                  textAlign: 'center',
                  ...r2,
                }}
              >
                {title}
              </div>
            )}
            {overlay.subtitle && !vertical && (
              <div
                style={{
                  fontFamily: FONT_TITLE,
                  fontSize: S(isQuote || isOutro ? 78 : 64),
                  color: C.goldDark,
                  letterSpacing: isQuote || isOutro ? 16 : 14,
                  marginTop: isQuote || isOutro ? 14 : 4,
                  ...r3,
                }}
              >
                {overlay.subtitle}
              </div>
            )}
            {note && (
              <div
                style={{
                  fontFamily: FONT_BODY,
                  fontSize: S(vertical ? 42 : isQuote || isOutro ? 34 : 40),
                  color: C.inkSoft,
                  letterSpacing: vertical ? 12 : isQuote || isOutro ? 6 : 8,
                  marginTop: vertical ? 22 : isQuote || isOutro ? 26 : 18,
                  ...r4,
                }}
              >
                {note}
              </div>
            )}
            {isCommentary && scene.items.map((it, j) => {
              const p = interpolate(frame, [36 + j * 10, 50 + j * 10], [0, 1], CLAMP);
              return (
                <div key={j} style={{ display: 'flex', alignItems: 'baseline', gap: 22, marginTop: j === 0 ? 26 : 10, opacity: p, transform: `translateY(${(1 - p) * 16}px)` }}>
                  <span style={{ fontFamily: FONT_TITLE, fontSize: S(40), color: C.cinnabar, whiteSpace: 'nowrap', minWidth: 150, textAlign: 'right' }}>{it.name}</span>
                  <span style={{ fontFamily: FONT_BODY, fontSize: S(40), color: C.ink, lineHeight: 1.45, maxWidth: 760 }}>{it.text}</span>
                </div>
              );
            })}
            {isMorph && from && to && (
              <>
                <div style={{ opacity: show, transform: `translateY(${(1 - show) * 24}px)`, marginTop: 22, display: 'flex', alignItems: 'baseline', gap: 22 }}>
                  <span style={{ fontFamily: FONT_SEAL, fontSize: S(110), color: C.cinnabar, lineHeight: 1 }}>{from.name}</span>
                  <span style={{ fontFamily: FONT_TITLE, fontSize: S(60), color: C.inkSoft }}>→</span>
                  <span style={{ fontFamily: FONT_SEAL, fontSize: S(110), color: C.cinnabar, lineHeight: 1 }}>{to.name}</span>
                </div>
                <div style={{ fontFamily: FONT_TITLE, fontSize: S(46), color: C.goldDark, letterSpacing: 14, marginTop: 10, opacity: show }}>
                  {to.title}
                </div>
              </>
            )}
          </>
        )}
        {overlay.stamp && !isOutro && <Seal text="易經" size={96} style={{ right: 230, top: 330 }} stamp={stamp} />}
        {next && (
          <div
            style={{
              opacity: interpolate(frame, [70, 90], [0, 1], CLAMP),
              marginTop: 44,
              display: 'flex',
              alignItems: 'center',
              gap: 34,
            }}
          >
            {/* 印章与预告框同一行：印章在左，框在右，互不遮挡 */}
            <Seal text="易經" size={96} stamp={stamp} style={{ position: 'relative' }} />
            <div
              style={{
                padding: '16px 34px',
                border: `1.5px solid ${C.goldDark}`,
                borderRadius: 4,
                display: 'flex',
                flexDirection: 'column',
                alignItems: 'center',
                background: 'rgba(251, 246, 234, 0.55)',
              }}
            >
              <div style={{ fontFamily: FONT_BODY, fontSize: S(34), color: C.goldDark, letterSpacing: 8 }}>{next.label}</div>
              <div style={{ fontFamily: FONT_TITLE, fontSize: S(Math.min(60, Math.floor(620 / next.text.length))), color: C.ink, letterSpacing: 6, marginTop: 8, whiteSpace: 'nowrap' }}>
                {next.text}
              </div>
            </div>
          </div>
        )}
      </div>
    </>
  );
  return body;
};
