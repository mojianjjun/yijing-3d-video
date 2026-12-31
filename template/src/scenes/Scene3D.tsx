import React from 'react';
import { interpolate, spring, useCurrentFrame, useVideoConfig } from 'remotion';
import * as THREE from 'three';
import { C } from '../theme';
import { getHexagram } from '../data/hexagrams';
import { hasYao, type Scene } from '../types';
import { BaguaWheel } from '../three/BaguaWheel';
import { Hexagram3D, YaoSpec } from '../three/Yao3D';
import { CAM_HEX, CAM_WHEEL } from '../three/rig';
import { CLAMP } from '../ui/Paper';

/* ---------- 八卦盘（片头） ---------- */
export const WheelScene: React.FC = () => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const appear = spring({ frame, fps, config: { damping: 16, stiffness: 60, mass: 0.8 } });
  const spin = frame * 0.005;
  const bob = Math.sin(frame * 0.035) * 0.12;
  return (
    <group rotation={[0, spin, 0]} position={[0, bob, 0]} scale={[appear, appear, appear]}>
      <BaguaWheel taijiSpin={spin * 0.9} />
    </group>
  );
};

/* ---------- 卦象：生长 + 可选爻变 ---------- */
export const HexScene: React.FC<{
  lines: (0 | 1)[];
  to?: (0 | 1)[]; // 目标卦：有则演示爻变
  morphAt?: number; // 爻变开始帧（场景内）
  dim?: number; // 整体透明度（quote 场景退为背景）
  appear?: boolean; // 是否播放生长动画
  highlight?: number; // 高亮第几爻（0 起）；其余爻压暗
  fast?: boolean; // 抖音节奏：爻快速弹出
  others?: number; // 没被讲的爻相对整体的透明度倍率（精讲 0.45，短视频 0.3）
}> = ({ lines, to, morphAt = 48, dim = 1, appear = true, highlight, fast, others = 0.3 }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const MORPH_LEN = 36;
  const t = to ? interpolate(frame, [morphAt, morphAt + MORPH_LEN], [0, 1], CLAMP) : 0;
  const glow = to
    ? interpolate(frame, [morphAt - 8, morphAt + MORPH_LEN * 0.5, morphAt + MORPH_LEN + 22], [0, 1, 0], CLAMP)
    : 0;
  const gold = new THREE.Color(C.gold);
  const lacquer = new THREE.Color(C.lacquer);
  const specs: YaoSpec[] = lines.map((yang, k) => {
    const g = appear
      ? fast
        ? spring({ frame: frame - k * 2, fps, config: { damping: 13, stiffness: 220 } })
        : spring({ frame: frame - 6 - k * 6, fps, config: { damping: 14, stiffness: 90 } })
      : 1;
    const s0 = yang ? 0 : 1; // 0 阳 1 阴
    const s1 = to ? (to[k] ? 0 : 1) : s0;
    const split = to ? interpolate(t, [0, 1], [s0, s1]) : s0;
    const changing = to !== undefined && s0 !== s1;
    const focused = highlight !== undefined && k === highlight;
    const othersDim = highlight !== undefined && !focused;
    // 高亮爻：生长完成后亮起并缓慢呼吸
    const pulse = focused
      ? interpolate(frame, [fast ? 10 : 24, fast ? 22 : 40], [0, 1], CLAMP) * (0.55 + 0.2 * Math.sin(frame * 0.09))
      : 0;
    return {
      split,
      grow: g,
      color: gold.clone().lerp(lacquer, split).getStyle(),
      // 被讲的爻即使处在半透明背景里（quote 场景 dim=0.5）也保持清晰
      opacity: othersDim ? dim * others : focused && dim < 1 ? Math.min(1, dim + 0.5) : dim,
      glow: changing ? glow : pulse,
    };
  });
  // 轻摆约 ±2°（单位是弧度：0.035）、周期约 4 秒：推近到上限之后靠它和纸纹流动让画面一直活着。
  // 2026-12-28 实测：抖音版卦象缩小后，原来的摆幅在屏幕上看不出来，ep101 第 2 场被判静止 2.6 秒
  const sway = Math.sin(frame * 0.05) * 0.035;
  // 缓慢推近：每秒约放大 2.6%，让静止讲述时画面仍有变化。
  // 基础尺寸 0.95、最多放到 1.085 倍：放到头时顶部爻也不会顶进角落标签、底部爻不会压到下方文字
  const zoom = 0.95 * Math.min(1 + frame * 0.0009, 1.085);
  return <Hexagram3D specs={specs} sway={sway} zoom={zoom} />;
};

/* ---------- 按场景类型分派 ---------- */
// long：精讲。讲解时卦象是常驻坐标，淡化得少；短视频（抖音）淡化得多，突出文字
export const Scene3D: React.FC<{ scene: Scene; long?: boolean }> = ({ scene, long }) => {
  const DIM_TEXT = long ? 0.55 : 0.32;      // commentary / principle / 处境
  const DIM_QUOTE = long ? 0.65 : 0.5;     // quote / story
  const OTHERS = long ? 0.45 : 0.3;        // 没被讲的爻相对整体的倍率
  switch (scene.type) {
    case 'wheel':
      return <WheelScene />;
    case 'hexagram':
      return <HexScene lines={getHexagram(scene.hexagram).lines} highlight={yaoIndex(scene)} />;
    case 'hook':
      return scene.hexagram !== undefined ? (
        <HexScene lines={getHexagram(scene.hexagram).lines} highlight={yaoIndex(scene)} fast />
      ) : null;
    case 'principle':
      return <HexScene lines={getHexagram(scene.hexagram).lines} appear={false} dim={DIM_TEXT} others={OTHERS} highlight={yaoIndex(scene)} />;
    case 'outro':
      return <HexScene lines={getHexagram(scene.hexagram).lines} appear={false} dim={DIM_QUOTE} others={OTHERS} highlight={yaoIndex(scene)} />;
    case 'commentary':
    case 'story':
      // 资料卡：有卦则压暗常驻，没有则不出三维
      return scene.hexagram !== undefined ? (
        <HexScene lines={getHexagram(scene.hexagram).lines} appear={false} dim={DIM_TEXT} others={OTHERS} highlight={yaoIndex(scene)} />
      ) : null;
    case 'morph':
      return (
        <HexScene
          lines={getHexagram(scene.from).lines}
          to={getHexagram(scene.to).lines}
          morphAt={scene.morphAt ?? 48}
        />
      );
    case 'quote':
      return scene.hexagram ? (
        <HexScene lines={getHexagram(scene.hexagram).lines} appear={false} dim={DIM_QUOTE} others={OTHERS} highlight={yaoIndex(scene)} />
      ) : null;
    default:
      return null; // text：纯文字
  }
};

// yao 字段转成 0 起的下标；用九 / 用六（0）没有对应的爻，不高亮
const yaoIndex = (scene: Scene): number | undefined => (hasYao(scene) && scene.yao >= 1 ? scene.yao - 1 : undefined);

// 每个场景对应的机位
export const cameraFor = (scene: Scene) => (scene.type === 'wheel' ? CAM_WHEEL : CAM_HEX);
