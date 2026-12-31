export const C = {
  paper: '#F3EBD8',
  paperLight: '#FBF6EA',
  ink: '#1C1A17',
  inkSoft: '#4A433B',
  cinnabar: '#B23A2E',
  gold: '#D6A84A',
  goldDark: '#8A6D2A',
  lacquer: '#2B2521',
};

// 只用系统/开源字体：楷体（标题）、Noto Serif SC / 宋体（正文）
export const FONT_TITLE = '"KaiTi", "楷体", "STKaiti", "Noto Serif SC", "SimSun", serif';
export const FONT_BODY = '"Noto Serif SC", "SimSun", "KaiTi", serif';
// 崇羲篆体：只用于片名和卦名。CC BY-ND 3.0 台灣（可商用，须署名，不得改作），发布时须带上下面这行署名。
// 本机未安装时回退楷体，画面不会出方框。
export const FONT_SEAL = '"Chong Xi Small Seal", "KaiTi", "楷体", "STKaiti", "Noto Serif SC", "SimSun", serif';
export const FONT_ATTRIBUTION = '篆书字体：崇羲篆体（王心怡、季旭昇，CC BY-ND 3.0 TW）';

// 宣纸颗粒：SVG 噪点，偏棕、低透明度
export const NOISE =
  'url("data:image/svg+xml,%3Csvg xmlns=\'http://www.w3.org/2000/svg\' width=\'320\' height=\'320\'%3E%3Cfilter id=\'n\'%3E%3CfeTurbulence type=\'fractalNoise\' baseFrequency=\'0.85\' numOctaves=\'3\' stitchTiles=\'stitch\'/%3E%3CfeColorMatrix values=\'0 0 0 0 0.36 0 0 0 0 0.28 0 0 0 0 0.16 0 0 0 0.16 0\'/%3E%3C/filter%3E%3Crect width=\'100%25\' height=\'100%25\' filter=\'url(%23n)\'/%3E%3C/svg%3E")';

import platform from './data/platform.json';

export const W = 1080;
export const H = 1920;
export const FPS = 30;
export const CANVAS_SHIFT = -380; // 慢节奏：3D 画布上移，下方 1070px 起放文字

// 平台界面遮挡区（像素）。抖音的账号名、文案、音乐条会盖住画面底部约 480px，右侧按钮列约 150px，
// 所以抖音版的字幕、文字、印章都必须收进安全区。数值与依据见 data/platform.json，成片检查脚本读同一份文件。
export const SAFE: Record<'douyin' | 'classic', { top: number; bottom: number; left: number; right: number }> = {
  douyin: platform.douyin.safe,
  classic: platform.classic.safe,
};

// 版式：每个节奏一套。canvasTop / canvasScale 把 3D 层整体缩放上移；textTop 是文字块起点；captionTop 是字幕带。
// 抖音那套的每个数都落在安全区（y 220–1440、x 60–930）之内。
export type Layout = {
  canvasTop: number; canvasScale: number; canvasLeft: number;
  contentShift: number;          // 内容列中心相对画面中线的偏移：安全区左右不对称，抖音要左移 45px
  textTop: number; textTopAlt: number; captionTop: number; titleMax: number;
  boundaryTop: number;            // 边界卡没有三维内容，上移到安全区中间，免得上半屏空着
  railTop?: number;               // 精讲：六步进度轨的 y（卦象与文字之间）
  tag: { tl: React.CSSProperties; tr: React.CSSProperties };
  frameSeal: React.CSSProperties; stampSeal: React.CSSProperties;
  nextGap: number; nextMax: number; nextSeal: boolean;
};
export const LAYOUT: Record<'douyin' | 'classic' | 'long', Layout> = {
  // 精讲：卦象缩到 0.8，让出一条带给六步进度轨；文字与字幕位置同慢节奏
  long: {
    canvasTop: CANVAS_SHIFT + 40, canvasScale: 0.8, canvasLeft: 0, contentShift: 0,
    textTop: 1070, textTopAlt: 1100, captionTop: 1726, titleMax: 850, boundaryTop: 1100, railTop: 880,
    tag: { tl: { left: 104, top: 118 }, tr: { right: 104, top: 118 } },
    frameSeal: { right: 72, bottom: 74 },
    stampSeal: { right: 230, top: 1400 },
    nextGap: 44, nextMax: 620, nextSeal: true,
  },
  douyin: {
    // 三维层里卦象占 y 465–1460：缩放 0.62、上移后落在页面 y 240–857；左移 45 让中心对到安全区中心
    canvasTop: -48, canvasScale: 0.62, canvasLeft: -45, contentShift: -45,
    textTop: 900, textTopAlt: 930, captionTop: 1352, titleMax: 810, boundaryTop: 640,
    tag: { tl: { left: 196, top: 254 }, tr: { right: 190, top: 366 } },
    frameSeal: { left: 76, top: 242 },
    stampSeal: { right: 190, top: 252 },
    nextGap: 14, nextMax: 480, nextSeal: false,
  },
  classic: {
    canvasTop: CANVAS_SHIFT, canvasScale: 1, canvasLeft: 0, contentShift: 0,
    textTop: 1070, textTopAlt: 1100, captionTop: 1726, titleMax: 850, boundaryTop: 1100,
    tag: { tl: { left: 104, top: 118 }, tr: { right: 104, top: 118 } },
    frameSeal: { right: 72, bottom: 74 },
    stampSeal: { right: 230, top: 1400 },
    nextGap: 44, nextMax: 620, nextSeal: true,
  },
};
