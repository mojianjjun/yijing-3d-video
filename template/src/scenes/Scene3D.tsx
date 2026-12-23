import React from 'react';
import { interpolate, spring, useCurrentFrame, useVideoConfig } from 'remotion';
import * as THREE from 'three';
import { C } from '../theme';
import { getHexagram } from '../data/hexagrams';
import type { Scene } from '../types';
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
}> = ({ lines, to, morphAt = 48, dim = 1, appear = true }) => {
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
    const g = appear ? spring({ frame: frame - 6 - k * 6, fps, config: { damping: 14, stiffness: 90 } }) : 1;
    const s0 = yang ? 0 : 1; // 0 阳 1 阴
    const s1 = to ? (to[k] ? 0 : 1) : s0;
    const split = to ? interpolate(t, [0, 1], [s0, s1]) : s0;
    const changing = to !== undefined && s0 !== s1;
    return {
      split,
      grow: g,
      color: gold.clone().lerp(lacquer, split).getStyle(),
      opacity: dim,
      glow: changing ? glow : 0,
    };
  });
  const sway = Math.sin(frame * 0.012) * 0.4;
  return <Hexagram3D specs={specs} sway={sway} />;
};

/* ---------- 按场景类型分派 ---------- */
export const Scene3D: React.FC<{ scene: Scene }> = ({ scene }) => {
  switch (scene.type) {
    case 'wheel':
      return <WheelScene />;
    case 'hexagram':
      return <HexScene lines={getHexagram(scene.hexagram).lines} />;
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
        <HexScene lines={getHexagram(scene.hexagram).lines} appear={false} dim={0.5} />
      ) : null;
    default:
      return null; // text：纯文字
  }
};

// 每个场景对应的机位
export const cameraFor = (scene: Scene) => (scene.type === 'wheel' ? CAM_WHEEL : CAM_HEX);
