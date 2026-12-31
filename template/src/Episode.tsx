import React from 'react';
import { AbsoluteFill, Sequence, staticFile } from 'remotion';
import { Audio } from '@remotion/media';
import { ThreeCanvas } from '@remotion/three';
import * as THREE from 'three';
import { C, FPS, H, LAYOUT, W } from './theme';
import { hasYao, type EpisodeData } from './types';
import { CameraDirector, Lights } from './three/rig';
import { Scene3D, cameraFor } from './scenes/Scene3D';
import { Frame, Paper, PaperFlash } from './ui/Paper';
import { OverlayView } from './ui/Overlay';
import { Caption } from './ui/Caption';
import { CuoZongView, RelationsView, RulerView, TrigramsView } from './ui/DiagramScenes';
import type { Scene } from './types';

// 总帧数 = 各场景帧数之和
export const totalFrames = (ep: EpisodeData) => ep.scenes.reduce((a, s) => a + s.frames, 0);

export const Episode: React.FC<EpisodeData> = (ep) => {
  const lead = ep.lead ?? 24;
  const subtitles = ep.subtitles ?? true;
  // 节奏预设：douyin 字号放大 1.3 倍，场景切换不闪白（抖音没有耐心看转场）
  const douyin = ep.pace === 'douyin';
  const scale = douyin ? 1.2 : 1;
  const L = LAYOUT[douyin ? 'douyin' : ep.kind === 'long' ? 'long' : 'classic'];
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
      <div style={{ position: 'absolute', left: L.canvasLeft, top: L.canvasTop, width: W, height: H, transform: `scale(${L.canvasScale})`, transformOrigin: '50% 0' }}>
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
              <Scene3D scene={s} long={ep.kind === 'long'} />
            </Sequence>
          ))}
        </ThreeCanvas>
      </div>

      {/* 二维示意图：上下卦分解、爻位标尺、爻关系线、错综对照 */}
      {ep.scenes.map((s, i) =>
        isDiagram(s) ? (
          <Sequence key={`dia-${i}`} from={STARTS[i]} durationInFrames={F[i]}>
            {s.type === 'trigrams' && <TrigramsView scene={s} />}
            {s.type === 'ruler' && <RulerView scene={s} />}
            {s.type === 'relations' && <RelationsView scene={s} />}
            {s.type === 'cuozong' && <CuoZongView scene={s} />}
          </Sequence>
        ) : null,
      )}

      {/* 边框 + 落款 */}
      <Frame sealStyle={L.frameSeal} />

      {/* 文字层：写了 overlay，或指定了爻（爻题、爻辞自动带出）才渲染 */}
      {ep.scenes.map((s, i) =>
        s.overlay || hasYao(s) ? (
          <Sequence key={i} from={STARTS[i]} durationInFrames={F[i]}>
            <OverlayView overlay={s.overlay ?? {}} scene={s} scale={scale} L={L} rail={ep.kind === 'long' ? ep.steps : undefined} />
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

      {/* 逐句字幕：与配音同时出现，按配音时长切换 */}
      {subtitles &&
        ep.scenes.map((s, i) =>
          s.voice && s.voiceFile && s.voiceDur ? (
            <Sequence key={`cap-${i}`} from={STARTS[i] + lead} durationInFrames={Math.max(1, Math.round(s.voiceDur * FPS))}>
              <Caption text={s.voice} durationInFrames={Math.max(1, Math.round(s.voiceDur * FPS))} top={L.captionTop} shift={L.contentShift} />
            </Sequence>
          ) : null,
        )}

      {/* 场景边界闪白 */}
      {/* classic 节奏在场景边界闪白；douyin 节奏直接切 */}
      {!douyin &&
        STARTS.slice(1).map((at) => <PaperFlash key={at} at={at} />)}
    </AbsoluteFill>
  );
};

export const EPISODE_FPS = FPS;

// 二维示意图场景：在三维层之上单独渲染，与三维爻同色、同区域
const isDiagram = (s: Scene) => s.type === 'trigrams' || s.type === 'ruler' || s.type === 'relations' || s.type === 'cuozong';
