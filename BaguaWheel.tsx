import React from 'react';
import { C } from '../theme';
import { TRIGRAMS, XIAN_TIAN_ORDER } from '../data/trigrams';
import { Trigram3D } from './Yao3D';

// 几何拼出的太极（左黑右白，白头在上）
export const Taiji: React.FC<{ radius?: number }> = ({ radius = 1.7 }) => {
  const r = radius;
  const white = '#F8F2E4';
  const mat = (color: string) => (
    <meshStandardMaterial color={color} roughness={0.55} metalness={0.05} />
  );
  return (
    <group rotation={[-Math.PI / 2, 0, 0]}>
      <mesh position={[0, 0, 0.004]}>
        <circleGeometry args={[r, 64, Math.PI / 2, Math.PI]} />
        {mat(C.ink)}
      </mesh>
      <mesh position={[0, 0, 0.004]}>
        <circleGeometry args={[r, 64, -Math.PI / 2, Math.PI]} />
        {mat(white)}
      </mesh>
      <mesh position={[0, r / 2, 0.008]}>
        <circleGeometry args={[r / 2, 48]} />
        {mat(white)}
      </mesh>
      <mesh position={[0, -r / 2, 0.008]}>
        <circleGeometry args={[r / 2, 48]} />
        {mat(C.ink)}
      </mesh>
      <mesh position={[0, r / 2, 0.012]}>
        <circleGeometry args={[r / 8, 32]} />
        {mat(C.ink)}
      </mesh>
      <mesh position={[0, -r / 2, 0.012]}>
        <circleGeometry args={[r / 8, 32]} />
        {mat(white)}
      </mesh>
      <mesh position={[0, 0, 0.02]}>
        <torusGeometry args={[r + 0.03, 0.035, 12, 96]} />
        <meshStandardMaterial color={C.gold} metalness={0.75} roughness={0.3} />
      </mesh>
    </group>
  );
};

// 八卦盘：双环 + 八个三画卦 + 中央太极
export const BaguaWheel: React.FC<{ taijiSpin?: number }> = ({ taijiSpin = 0 }) => {
  const R = 3.3;
  const ringMat = <meshStandardMaterial color={C.gold} metalness={0.75} roughness={0.3} />;
  return (
    <group>
      <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, -0.08, 0]}>
        <circleGeometry args={[R + 0.95, 96]} />
        <meshStandardMaterial color="#E4D6B3" transparent opacity={0.55} roughness={0.9} />
      </mesh>
      <mesh rotation={[-Math.PI / 2, 0, 0]}>
        <torusGeometry args={[R + 0.95, 0.055, 14, 160]} />
        {ringMat}
      </mesh>
      <mesh rotation={[-Math.PI / 2, 0, 0]}>
        <torusGeometry args={[R - 0.95, 0.045, 14, 160]} />
        {ringMat}
      </mesh>
      <group rotation={[0, taijiSpin, 0]} position={[0, 0.02, 0]}>
        <Taiji radius={1.7} />
      </group>
      {XIAN_TIAN_ORDER.map((key, i) => {
        const theta = (i / 8) * Math.PI * 2;
        return (
          <group
            key={key}
            position={[Math.sin(theta) * R, 0.1, -Math.cos(theta) * R]}
            rotation={[0, Math.PI - theta, 0]}
          >
            <Trigram3D trigram={TRIGRAMS[key]} />
          </group>
        );
      })}
    </group>
  );
};
