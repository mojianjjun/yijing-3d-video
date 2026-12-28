import React from 'react';
import { C } from '../theme';
import type { Trigram } from '../data/trigrams';

export type YaoSpec = {
  split: number; // 0 = 阳（整条），1 = 阴（断开）；中间值即爻变过程
  grow: number; // 0..1 从中间生长
  color: string;
  opacity: number;
  glow: number; // 0..1 爻变时的微光
};

type YaoProps = {
  spec: YaoSpec;
  y: number;
  len: number;
  w: number; // 卦面内的宽度
  h: number; // 厚度
  gap: number; // 阴爻断口
};

// 一根爻：沿 X 轴延伸，沿 Y 轴堆叠，Z 为厚度
export const Yao3D: React.FC<YaoProps> = ({ spec, y, len, w, h, gap }) => {
  const { split, grow, color, opacity, glow } = spec;
  const sx = Math.max(grow, 0.001);
  const material = (
    <meshStandardMaterial
      color={color}
      metalness={0.5}
      roughness={0.38}
      transparent
      opacity={opacity}
      emissive={C.gold}
      emissiveIntensity={glow * 0.9}
    />
  );

  if (split < 0.02) {
    return (
      <group position={[0, y, 0]} scale={[sx, 1, 1]}>
        <mesh>
          <boxGeometry args={[len, w, h]} />
          {material}
        </mesh>
      </group>
    );
  }

  const halfLen = (len - gap * split) / 2;
  const offset = len / 2 - halfLen / 2;
  return (
    <group position={[0, y, 0]} scale={[sx, 1, 1]}>
      {[-1, 1].map((s) => (
        <mesh key={s} position={[s * offset, 0, 0]}>
          <boxGeometry args={[halfLen, w, h]} />
          {material}
        </mesh>
      ))}
    </group>
  );
};

// 立体重卦：6 爻自下而上
export const Hexagram3D: React.FC<{
  specs: YaoSpec[];
  sway?: number;
  len?: number;
  gapY?: number;
  zoom?: number; // 整体缩放，用来做缓慢推近，避免画面长时间静止
}> = ({ specs, sway = 0, len = 3.4, gapY = 0.72, zoom = 1 }) => {
  const n = specs.length;
  return (
    <group rotation={[0, sway, 0]} scale={[zoom, zoom, zoom]}>
      {specs.map((spec, k) => (
        <Yao3D
          key={k}
          spec={spec}
          y={(k - (n - 1) / 2) * gapY}
          len={len}
          w={0.36}
          h={0.28}
          gap={0.48}
        />
      ))}
    </group>
  );
};

// 平放的三画卦：爻线沿切向，初爻靠内、上爻靠外（局部 +Z 为径向向外）
export const Trigram3D: React.FC<{ trigram: Trigram }> = ({ trigram }) => (
  <group rotation={[Math.PI / 2, 0, 0]}>
    {trigram.lines.map((yang, k) => (
      <Yao3D
        key={k}
        spec={{
          split: yang ? 0 : 1,
          grow: 1,
          color: yang ? C.gold : C.lacquer,
          opacity: 1,
          glow: 0,
        }}
        y={(k - 1) * 0.42}
        len={1.3}
        w={0.22}
        h={0.16}
        gap={0.18}
      />
    ))}
  </group>
);
