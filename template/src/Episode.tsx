import React from 'react';
import { AbsoluteFill, Sequence, staticFile } from 'remotion';
import { Audio } from '@remotion/media';
import { ThreeCanvas } from '@remotion/three';
import * as THREE from 'three';
import { C, CANVAS_SHIFT, FPS, H, W } from './theme';
import type { EpisodeData } from './types';
import { CameraDirector, Lights } from './three/rig';
import { Scene3D, cameraFor } from './scenes/Scene3D';
import { Frame, Paper, PaperFlash } from './ui/Paper';
import { OverlayView } from './ui/Overlay';

// 总帧数 = 各场景帧数之和
export const totalFrames = (ep: EpisodeData) => ep.scenes.reduce((a, s) => a + s.frames, 0);

export const Episode: React.FC<EpisodeData> = (ep) => {
  const lead = ep.lead ?? 24;
  const F = ep.scenes.map((s) => s.frames);
  const STARTS = F.map((_, i) => F.slice(0, i).reduce((a, b) => a + b, 0));
  const sceneAt = (frame: number) => {
    let idx = 0;
    for (let i = 0; i < STARTS.length; i++) if (frame >= STARTS[i]) idx = i;
    return idx;
  };

  return (
    <AbsoluteFill style={{ backgroundColor: C.paper }}>
      <Paper />

      {/* 3D 层：整集共用一个 ThreeCanvas，场景用 Sequence(layout="none") 切换 */}
      <div style={{ position: 'absolute', left: 0, top: CANVAS_SHIFT, width: W, height: H }}>
        <ThreeCanvas
          width={W}
          height={H}
          camera={{ fov: 40, near: 0.1, far: 100, position: [0, 18, 14] }}
          // NoToneMapping 保持金色饱和；alpha 让宣纸底透出来
          gl={{ antialias: true, alpha: true, toneMapping: THREE.NoToneMapping }}
          onCreated={({ gl }) => gl.setClearColor(0x000000, 0)}
        >
          <Lights />
          <CameraDirector cameras={ep.scenes.map(cameraFor)} sceneAt={sceneAt} />
          {ep.scenes.map((s, i) => (
            <Sequence key={i} layout="none" from={STARTS[i]} durationInFrames={F[i]}>
              <Scene3D scene={s} />
            </Sequence>
          ))}
        </ThreeCanvas>
      </div>

      {/* 边框 + 落款 */}
      <Frame />

      {/* 文字层 */}
      {ep.scenes.map((s, i) =>
        s.overlay ? (
          <Sequence key={i} from={STARTS[i]} durationInFrames={F[i]}>
            <OverlayView overlay={s.overlay} scene={s} />
          </Sequence>
        ) : null,
      )}

      {/* 配音：场景开始 lead 帧后出声 */}
      {ep.scenes.map((s, i) =>
        s.voiceFile ? (
          <Sequence key={i} from={STARTS[i] + lead} durationInFrames={Math.max(1, F[i] - lead)}>
            <Audio src={staticFile(s.voiceFile)} volume={0.95} />
          </Sequence>
        ) : null,
      )}

      {/* 场景边界闪白 */}
      {STARTS.slice(1).map((at) => (
        <PaperFlash key={at} at={at} />
      ))}
    </AbsoluteFill>
  );
};

export const EPISODE_FPS = FPS;
