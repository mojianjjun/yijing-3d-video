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

export const W = 1080;
export const H = 1920;
export const FPS = 30;
export const CANVAS_SHIFT = -380; // 3D 画布上移，下方 1070px 起放文字
