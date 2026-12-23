// 一集视频的数据结构
// content/epNNN.json 是人写的源文件；scripts/tts.py 会补上 frames / voiceFile，
// 输出到 src/data/episodes/epNNN.json，再通过 --props 传给 Remotion。

export type TagPos = 'tl' | 'tr' | 'bl' | 'br';

export type Overlay = {
  tag?: string; // 竖排小标签（赭金）
  tagPos?: TagPos; // 标签位置，默认 tr
  kicker?: string; // 小字（朱砂），如「第一卦」
  title?: string; // 大字
  titleSize?: number; // 默认 210（quote 场景 176；vertical 时 236）
  vertical?: boolean; // 标题竖排（片头用），标题后自动加一条金色分隔线
  subtitle?: string; // 中字（赭金），如「乾為天」
  note?: string; // 小字（墨灰）
  noteAfter?: number; // note 延迟出现的帧数，默认 52
  stamp?: boolean; // 是否盖朱砂大印（quote 场景用）
};

type SceneBase = {
  overlay?: Overlay;
  min?: number; // 场景最短秒数
  voice?: string; // 口播文案（tts.py 据此生成配音）
};

export type WheelScene = SceneBase & { type: 'wheel' }; // 3D 八卦盘 + 太极
export type HexagramScene = SceneBase & { type: 'hexagram'; hexagram: HexRef }; // 一卦生长
export type MorphScene = SceneBase & { type: 'morph'; from: HexRef; to: HexRef; morphAt?: number }; // 爻变
export type QuoteScene = SceneBase & { type: 'quote'; hexagram?: HexRef }; // 金句（卦象退为背景）
export type TextScene = SceneBase & { type: 'text' }; // 纯文字，无 3D

export type HexRef = number | string; // 卦序 1–64，或卦名「乾」/「乾」

export type SceneInput = WheelScene | HexagramScene | MorphScene | QuoteScene | TextScene;

export type EpisodeInput = {
  id: string; // ep001
  title?: string;
  voice?: string; // edge-tts 音色，默认 zh-CN-YunjianNeural
  rate?: string; // 语速，默认 -8%
  lead?: number; // 场景开始到出声的帧数，默认 24
  tail?: number; // 读完后的留白秒数，默认 1.3
  scenes: SceneInput[];
};

// 运行时（tts.py 输出）
export type Scene = SceneInput & { frames: number; voiceFile?: string };
export type EpisodeData = {
  id: string;
  title?: string;
  lead: number;
  scenes: Scene[];
};
