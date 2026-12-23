import React from 'react';
import * as THREE from 'three';
import { useThree } from '@react-three/fiber';
import { useCurrentFrame } from 'remotion';

type V3 = [number, number, number];
export type CameraSpec = { position: V3; target: V3 };

// 两种机位：俯视八卦盘 / 正视卦象
export const CAM_WHEEL: CameraSpec = { position: [0, 18, 14], target: [0, 0, 0] };
export const CAM_HEX: CameraSpec = { position: [0, 0.6, 12.5], target: [0, 0, 0] };

export const Lights: React.FC = () => (
  <>
    <ambientLight intensity={0.75} />
    <directionalLight position={[5, 12, 8]} intensity={1.6} />
    <directionalLight position={[-8, 6, -6]} intensity={0.6} color="#ffe3b8" />
    <pointLight position={[0, 4, 2]} intensity={25} distance={20} decay={2} color="#ffd79a" />
  </>
);

// 按场景切换相机：所有相机运动都必须由 useCurrentFrame 驱动，禁止 useFrame
export const CameraDirector: React.FC<{ cameras: CameraSpec[]; sceneAt: (frame: number) => number }> = ({
  cameras,
  sceneAt,
}) => {
  const frame = useCurrentFrame();
  const camera = useThree((s) => s.camera) as THREE.PerspectiveCamera;
  const cfg = cameras[sceneAt(frame)] ?? CAM_HEX;
  camera.position.set(cfg.position[0], cfg.position[1], cfg.position[2]);
  camera.lookAt(cfg.target[0], cfg.target[1], cfg.target[2]);
  return null;
};
