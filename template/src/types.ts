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
  nextLabel?: string; // 收尾预告框的标签（繁体），来自卦级规划的下一步；不写则自动「下一爻 · 卦名 爻名」
  nextText?: string; // 收尾预告框正文（繁体），卦级规划里下一步的白话；不写则自动取下一爻原文
  noteAfter?: number; // note 延迟出现的帧数，默认 52
  stamp?: boolean; // 是否盖朱砂大印（quote 场景用）
};

type SceneBase = {
  overlay?: Overlay;
  min?: number; // 场景最短秒数
  voice?: string; // 口播文案（tts.py 据此生成配音）
  /** 读音替身（仅作用于本句配音，字幕仍显示原字） */
  pronounce?: Record<string, string>;
  /** 这句解读的依据（易传篇名或爻辞字面），只给人审看，不渲染、不进成片 */
  basis?: string;
  /** 本句换人读（引文声部），如经文用 zh-CN-YunyeNeural，与旁白区分 */
  voiceName?: string;
};

export type WheelScene = SceneBase & { type: 'wheel' }; // 3D 八卦盘 + 太极
// 一卦生长；yao 指定要讲的爻（1–6，乾、坤可用 0 表示用九 / 用六），该爻高亮，爻题与爻辞自动带出
export type HexagramScene = SceneBase & { type: 'hexagram'; hexagram: HexRef; yao?: number };
export type MorphScene = SceneBase & { type: 'morph'; from: HexRef; to: HexRef; morphAt?: number }; // 爻变
export type QuoteScene = SceneBase & { type: 'quote'; hexagram?: HexRef; yao?: number }; // 金句（卦象退为背景）
export type TextScene = SceneBase & { type: 'text' }; // 纯文字，无 3D
// —— 逐爻 60 秒专用 ——
export type HookScene = SceneBase & { type: 'hook'; hexagram?: HexRef; yao?: number }; // 开场断言：大字，卦象快速弹出
export type PrincipleScene = SceneBase & { type: 'principle'; hexagram: HexRef; yao?: number }; // 讲原则：卦象常驻压暗
export type BoundaryScene = SceneBase & { type: 'boundary' }; // 边界卡：什么情况下不适用
export type OutroScene = SceneBase & { type: 'outro'; hexagram: HexRef; yao: number }; // 收尾：金句盖章 + 自动预告下一爻

export type HexRef = number | string; // 卦序 1–64，或卦名「乾」/「乾」

// 节奏预设：classic 慢节奏古籍风（默认）；douyin 抖音逐爻（语速 +10%、留白短、字号放大、场景切换不闪白）
export type Pace = 'classic' | 'douyin';

// 类型守卫：这个场景指定了要讲的爻
export const hasYao = <T extends SceneInput>(s: T): s is T & { hexagram: HexRef; yao: number } =>
  (s.type === 'hexagram' || s.type === 'quote' || s.type === 'hook' || s.type === 'principle' || s.type === 'outro' ||
    s.type === 'ruler' || s.type === 'relations' || s.type === 'commentary' || s.type === 'story') &&
  s.yao !== undefined;

export type SceneInput = WheelScene | HexagramScene | MorphScene | QuoteScene | TextScene
  | HookScene | PrincipleScene | BoundaryScene | OutroScene
  | TrigramsScene | RulerScene | RelationsScene | CuoZongScene | CommentaryScene | StoryScene;

// —— 讲卦辞、彖传、爻位时的示意图组件（二维，与三维爻同色）——
export type TrigramsScene = SceneBase & { type: 'trigrams'; hexagram: HexRef }; // 上下卦分解再合成
export type RulerScene = SceneBase & { type: 'ruler'; hexagram: HexRef; yao?: number }; // 爻位标尺：位、九六、当位、中
export type RelationsScene = SceneBase & { type: 'relations'; hexagram: HexRef; yao?: number }; // 爻关系线：应、承、乘
export type CuoZongScene = SceneBase & { type: 'cuozong'; hexagram: HexRef }; // 错卦、本卦、综卦并列
// —— 资料卡 ——
export type CommentaryItem = { name: string; text: string };
export type CommentaryScene = SceneBase & { type: 'commentary'; hexagram?: HexRef; yao?: number; items: CommentaryItem[] }; // 注疏对照：多家并列
export type StoryScene = SceneBase & { type: 'story'; hexagram?: HexRef; yao?: number; person: string }; // 史例卡：人物 + 一句故事

export type EpisodeInput = {
  id: string; // ep001
  title?: string;
  voice?: string; // edge-tts 音色，默认 zh-CN-YunjianNeural
  rate?: string; // 语速，默认 -8%
  lead?: number; // 场景开始到出声的帧数，默认 24
  tail?: number; // 读完后的留白秒数，默认 1.3
  subtitles?: boolean; // 是否烧录逐句字幕，默认 true
  pace?: Pace; // 节奏预设，默认 classic
  /** 读音替身表，对本集所有口播生效；与场景级 pronounce 合并，场景级优先 */
  pronounce?: Record<string, string>;
  scenes: SceneInput[];
};

// 运行时（tts.py 输出）
export type Scene = SceneInput & { frames: number; voiceFile?: string; voiceDur?: number };
export type EpisodeData = {
  id: string;
  title?: string;
  lead: number;
  subtitles?: boolean;
  pace?: Pace;
  kind?: 'overview' | 'long';                                   // 精讲 / 导览
  steps?: { yao: number; word: string; label?: string }[];      // 精讲：六步进度轨（字用繁体；label 是人物处境，如「第四年」）
  scenes: Scene[];
};
