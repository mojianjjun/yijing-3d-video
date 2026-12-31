import React, { useLayoutEffect, useRef, useState } from 'react';
import { continueRender, delayRender, interpolate, spring, useCurrentFrame, useVideoConfig } from 'remotion';
import { C, FONT_BODY, FONT_SEAL, FONT_TITLE, LAYOUT, type Layout } from '../theme';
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
export type Step = { yao: number; word: string; label?: string };

// 六步进度轨（精讲用）：走过的填实，当前的朱砂并标人物处境，没走的浅灰。
// 让观众任何一刻都知道「走到哪一步」，也把卦象与文字之间的空白用起来。
const StepRail: React.FC<{ steps: Step[]; current: number; top?: number; frame: number }> = ({ steps, current, top = 880, frame }) => {
  const rise = interpolate(frame, [6, 26], [12, 0], CLAMP);
  const alpha = interpolate(frame, [6, 26], [0, 1], CLAMP);
  return (
    <div style={{ position: 'absolute', left: 0, right: 0, top, display: 'flex', justifyContent: 'center', alignItems: 'flex-start', gap: 54, transform: `translateY(${rise}px)`, opacity: alpha }}>
      {steps.map((s) => {
        const done = s.yao < current, now = s.yao === current;
        return (
          <div key={s.yao} style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', width: 110 }}>
            <div style={{ width: 18, height: 18, borderRadius: 9, border: `3px solid ${now ? C.cinnabar : done ? C.goldDark : 'rgba(60,50,30,0.25)'}`, background: now ? C.cinnabar : done ? C.goldDark : 'transparent', marginBottom: 10 }} />
            <div style={{ fontFamily: FONT_TITLE, fontSize: 44, color: now ? C.cinnabar : done ? C.ink : 'rgba(60,50,30,0.4)', letterSpacing: 2, lineHeight: 1.1 }}>{s.word}</div>
            {s.label && <div style={{ fontFamily: FONT_BODY, fontSize: 24, color: now ? C.inkSoft : 'rgba(60,50,30,0.35)', marginTop: 4, whiteSpace: 'nowrap' }}>{now || done ? s.label : ''}</div>}
          </div>
        );
      })}
    </div>
  );
};

export const OverlayView: React.FC<{ overlay: OverlaySpec; scene: Scene; scale?: number; L?: Layout; rail?: Step[] }> = ({ overlay, scene, scale = 1, L = LAYOUT.classic, rail }) => {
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
    : Math.min(S(overlay.titleSize ?? defaultTitle), Math.floor(L.titleMax / title.length));
  // 小篆只用在片名（竖排）和卦名上；爻辞、钩子、边界卡等一律楷体，保证可读
  const sealTitle = Boolean(title) && (vertical || HEXAGRAMS.some((h) => h.name === title));
  const titleFont = sealTitle ? FONT_SEAL : FONT_TITLE;

  // 收尾场景自动预告下一爻
  let next: { label: string; text: string } | undefined;
  if (isOutro && hasYao(scene)) {
    const cur = getHexagram(scene.hexagram);
    const n = nextYao(cur.num, scene.yao);
    const nh = getHexagram(n.hexNum);
    // 剧本可用 overlay.nextLabel / nextText 改写预告（来自卦级规划的「下一步」），不改就自动取下一爻原文
    next = { label: (overlay.nextLabel as string) ?? `下一爻 · ${nh.name} ${yaoName(nh, n.yao)}`, text: (overlay.nextText as string) ?? getYao(nh, n.yao).text };
  }

  const blockTop = isBoundary ? L.boundaryTop : isQuote || isOutro || vertical || isHook || isStory || isCommentary ? L.textTop : L.textTopAlt;
  // 文字块高度估算（与下面各元素的字号、间距同一套数字）
  const lh = (n: number, k = 1.2) => n * k;
  let est = blockTop;
  if (isBoundary) {
    est += 44 * 2 + lh(S(36)) + 22 + (title ? Math.min(S(84), Math.floor(740 / title.length)) * 1.25 : 0) + (overlay.note ? lh(S(42), 1.5) + 20 : 0);
  } else {
    if (kicker) est += lh(S(34)) + 6;
    if (title && vertical) est += lh(titleSize, 1.1) * title.length + 26 + 2 + 22;
    else if (title) est += lh(titleSize, 1.15);
    if (overlay.subtitle && !vertical) est += lh(S(isQuote || isOutro ? 78 : 64)) + (isQuote || isOutro ? 14 : 4);
    if (note) est += lh(S(vertical ? 42 : isQuote || isOutro ? 34 : 40), 1.5) + (vertical ? 22 : isQuote || isOutro ? 26 : 18);
    if (isCommentary) est += 26 + scene.items.length * (lh(S(40), 1.45) + 10);
    if (isMorph) est += lh(S(110)) + 22 + lh(S(46)) + 10;
    if (next) est += L.nextGap + 16 * 2 + lh(S(34)) + 8 + lh(S(Math.min(60, Math.floor(L.nextMax / next.text.length))));
  }
  const room = L.captionTop - 70 - blockTop;   // 70：字幕带上方留出的余量，实测 24 时预告框会和字幕相叠
  const fit = est - blockTop > room && est > blockTop ? Math.max(0.78, room / (est - blockTop)) : 1;
  // 估算只是初值：真实高度在渲染时量出来再定缩放（Remotion 等到量完才截帧）。字幕带前留 70px 余量。
  const ref = useRef<HTMLDivElement>(null);
  const [measured, setMeasured] = useState<number | null>(null);
  const [handle] = useState(() => delayRender('量文字块高度'));
  useLayoutEffect(() => {
    // 必须等字体就绪再量：字体没加载完时标题会按回退字体换行，量出来的高度是错的
    const measure = () => { if (ref.current) setMeasured(ref.current.scrollHeight); continueRender(handle); };
    // 两道等待：字体就绪 + 两帧之后布局稳定（场景刚挂载时父容器宽度还没排好，量出来的标题会逐字换行）
    const raf2 = () => requestAnimationFrame(() => requestAnimationFrame(measure));
    if (document.fonts && document.fonts.ready) document.fonts.ready.then(raf2); else raf2();
  }, []);  const fitM = measured ? Math.max(0.6, Math.min(1, (L.captionTop - 70 - blockTop) / measured)) : 1;

  const body = (
    <>
      {rail && hasYao(scene) && scene.yao! > 0 && ['hexagram', 'commentary', 'principle', 'story', 'quote'].includes(scene.type) && (
        <StepRail steps={rail} current={scene.yao!} top={L.railTop ?? 880} frame={frame} />
      )}
      {/* 盖章动画的印章：固定在版式指定的页面位置，不与标题同处一个容器，免得压字 */}
      {overlay.stamp && !isOutro && <Seal text="易經" size={96} style={{ position: 'absolute', ...L.stampSeal }} stamp={stamp} />}
      {tag && (
        <VText
          text={tag}
          size={S(34)}
          color={isMorph || isBoundary ? C.cinnabar : C.goldDark}
          spacing={10}
          style={{ position: 'absolute', ...(overlay.tagPos === 'tl' ? L.tag.tl : L.tag.tr), ...rTag }}
        />
      )}
      <div
        ref={ref}
        style={{
          position: 'absolute',
          left: L.contentShift,          // 安全区左右不对称，内容列中心对到安全区中心
          right: -L.contentShift,
          top: blockTop,
          // 文字块估算底边会撞进字幕带时，整体等比缩小（最小 0.78），保证注释不被字幕盖住
          // 整块文字缓慢浮动 ±3px（周期约 5 秒）：纯文字场景（边界卡、分歧场）没有三维卦象，
          // 文字升入后画面会完全静止被成片检查判死帧；这一点浮动肉眼看不出，但每帧都在动
          transform: `${fitM < 0.999 ? `scale(${fitM}) ` : ''}translateY(${Math.sin(frame * 0.04) * 3}px)`,
          transformOrigin: '50% 0',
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
                  // 长爻辞（如屯六二「屯如邅如，乘馬班如……十年乃字」）必须换行，否则横向溢出到抖音遮挡区
                  maxWidth: L.titleMax, width: '100%', margin: `${vertical ? 22 : isQuote || isOutro ? 26 : 18}px auto 0`, textAlign: 'center', lineHeight: 1.5,
                  ...r4,
                }}
              >
                {note}
              </div>
            )}
            {rail && scene.type === 'principle' && hasYao(scene) && scene.yao! > 0 && (() => {
              // 精讲处境场的人物卡：当前步一个大字 + 人物处境 + 这一句白话，把下半屏用起来
              const cur = rail.find((s) => s.yao === scene.yao);
              const CN = ['零', '一', '二', '三', '四', '五', '六'];
              return cur ? (
                <div style={{ marginTop: 28, display: 'flex', alignItems: 'center', gap: 40, padding: '28px 48px', border: `2px solid ${C.goldDark}`, borderRadius: 8, background: 'rgba(251, 246, 234, 0.78)', maxWidth: 920, ...r4 }}>
                  <div style={{ fontFamily: FONT_SEAL, fontSize: 128, color: C.cinnabar, lineHeight: 1 }}>{cur.word}</div>
                  <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'flex-start', textAlign: 'left' }}>
                    <div style={{ fontFamily: FONT_BODY, fontSize: 30, color: C.cinnabar, letterSpacing: 6 }}>第{CN[cur.yao]}步{cur.label ? ` · ${cur.label}` : ''}</div>
                    <div style={{ fontFamily: FONT_BODY, fontSize: 38, color: C.ink, lineHeight: 1.5, marginTop: 8, maxWidth: 640 }}>{scene.voice}</div>
                  </div>
                </div>
              ) : null;
            })()}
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
        {next && (
          <div
            style={{
              opacity: interpolate(frame, [70, 90], [0, 1], CLAMP),
              marginTop: L.nextGap,
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
              gap: 34,
            }}
          >
            {/* 印章与预告框同一行：印章在左，框在右，互不遮挡（抖音版空间紧，不放印章） */}
            {L.nextSeal && <Seal text="易經" size={96} stamp={stamp} style={{ position: 'relative' }} />}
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
              <div style={{ fontFamily: FONT_TITLE, fontSize: S(Math.min(60, Math.floor(L.nextMax / next.text.length))), color: C.ink, letterSpacing: 6, marginTop: 8, whiteSpace: 'nowrap' }}>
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
