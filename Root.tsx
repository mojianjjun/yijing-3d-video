import React from 'react';
import { CalculateMetadataFunction, Composition } from 'remotion';
import { Episode, totalFrames } from './Episode';
import type { EpisodeData } from './types';
import { FPS, H, W } from './theme';
// 示例集（scripts/tts.py 生成）。渲染其他集用 --props=src/data/episodes/epNNN.json
import demo from './data/episodes/ep001.json';

const calculateMetadata: CalculateMetadataFunction<EpisodeData> = async ({ props }) => ({
  durationInFrames: totalFrames(props),
  defaultOutName: `${props.id}.mp4`,
});

export const RemotionRoot: React.FC = () => (
  <Composition
    id="Episode"
    component={Episode}
    durationInFrames={300}
    fps={FPS}
    width={W}
    height={H}
    defaultProps={demo as unknown as EpisodeData}
    calculateMetadata={calculateMetadata}
  />
);
