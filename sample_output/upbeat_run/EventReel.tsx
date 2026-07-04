// @ts-nocheck
  import React from 'react';
import {
  AbsoluteFill,
  Img,
  Sequence,
  staticFile,
  useCurrentFrame,
  interpolate,
} from 'remotion';

const SceneWithKenBurns: React.FC<{
  src: string;
  durationInFrames: number;
  children?: React.ReactNode;
}> = ({src, durationInFrames, children}) => {
  const frame = useCurrentFrame();
  const scale = interpolate(frame, [0, durationInFrames], [1, 1.08], {
    extrapolateRight: 'clamp',
  });
  return (
    <AbsoluteFill>
      <div style={{transform: `scale(${scale})`, width: '100%', height: '100%'}}>
        <Img src={src} style={{width: '100%', height: '100%', objectFit: 'cover'}} />
      </div>
      {children}
    </AbsoluteFill>
  );
};

export const EventReel: React.FC = () => {
  return (
    <AbsoluteFill style={{backgroundColor: 'black'}}>
      
  <Sequence from={0} durationInFrames={54} name="scene_00">
    <SceneWithKenBurns src={staticFile('images/DSC_6805.jpg')} durationInFrames={54}>
      <AbsoluteFill style={{justifyContent: 'flex-end', padding: 48}}>
        <h1 style={{color: 'white', fontSize: 56, fontFamily: 'sans-serif', textShadow: '0 2px 12px rgba(0,0,0,0.6)'}}>
          let's gooo!
        </h1>
      </AbsoluteFill>
    </SceneWithKenBurns>
  </Sequence>
  <Sequence from={54} durationInFrames={54} name="scene_01">
    <SceneWithKenBurns src={staticFile('images/DSC_6588.jpg')} durationInFrames={54}>
      <AbsoluteFill style={{justifyContent: 'flex-end', padding: 48}}>
        <h1 style={{color: 'white', fontSize: 56, fontFamily: 'sans-serif', textShadow: '0 2px 12px rgba(0,0,0,0.6)'}}>
          party mode: on
        </h1>
      </AbsoluteFill>
    </SceneWithKenBurns>
  </Sequence>
  <Sequence from={108} durationInFrames={54} name="scene_02">
    <SceneWithKenBurns src={staticFile('images/DSC_7254.jpg')} durationInFrames={54}>
      <AbsoluteFill style={{justifyContent: 'flex-end', padding: 48}}>
        <h1 style={{color: 'white', fontSize: 56, fontFamily: 'sans-serif', textShadow: '0 2px 12px rgba(0,0,0,0.6)'}}>
          here for it
        </h1>
      </AbsoluteFill>
    </SceneWithKenBurns>
  </Sequence>
  <Sequence from={162} durationInFrames={54} name="scene_03">
    <SceneWithKenBurns src={staticFile('images/DSC_6701.jpg')} durationInFrames={54}>
      <AbsoluteFill style={{justifyContent: 'flex-end', padding: 48}}>
        <h1 style={{color: 'white', fontSize: 56, fontFamily: 'sans-serif', textShadow: '0 2px 12px rgba(0,0,0,0.6)'}}>
          vibes only
        </h1>
      </AbsoluteFill>
    </SceneWithKenBurns>
  </Sequence>
  <Sequence from={216} durationInFrames={54} name="scene_04">
    <SceneWithKenBurns src={staticFile('images/DSC_6635.jpg')} durationInFrames={54}>
      <AbsoluteFill style={{justifyContent: 'flex-end', padding: 48}}>
        <h1 style={{color: 'white', fontSize: 56, fontFamily: 'sans-serif', textShadow: '0 2px 12px rgba(0,0,0,0.6)'}}>
          let's gooo!
        </h1>
      </AbsoluteFill>
    </SceneWithKenBurns>
  </Sequence>
  <Sequence from={270} durationInFrames={54} name="scene_05">
    <SceneWithKenBurns src={staticFile('images/AHD_6020.jpg')} durationInFrames={54}>
      <AbsoluteFill style={{justifyContent: 'flex-end', padding: 48}}>
        <h1 style={{color: 'white', fontSize: 56, fontFamily: 'sans-serif', textShadow: '0 2px 12px rgba(0,0,0,0.6)'}}>
          party mode: on
        </h1>
      </AbsoluteFill>
    </SceneWithKenBurns>
  </Sequence>
  <Sequence from={324} durationInFrames={45} name="scene_06">
    <SceneWithKenBurns src={staticFile('images/AHD_6157.jpg')} durationInFrames={45}>
      <AbsoluteFill style={{justifyContent: 'flex-end', padding: 48}}>
        <h1 style={{color: 'white', fontSize: 56, fontFamily: 'sans-serif', textShadow: '0 2px 12px rgba(0,0,0,0.6)'}}>
          here for it
        </h1>
      </AbsoluteFill>
    </SceneWithKenBurns>
  </Sequence>
  <Sequence from={369} durationInFrames={45} name="scene_07">
    <SceneWithKenBurns src={staticFile('images/AHD_6163.jpg')} durationInFrames={45}>
      <AbsoluteFill style={{justifyContent: 'flex-end', padding: 48}}>
        <h1 style={{color: 'white', fontSize: 56, fontFamily: 'sans-serif', textShadow: '0 2px 12px rgba(0,0,0,0.6)'}}>
          vibes only
        </h1>
      </AbsoluteFill>
    </SceneWithKenBurns>
  </Sequence>
  <Sequence from={414} durationInFrames={45} name="scene_08">
    <SceneWithKenBurns src={staticFile('images/AHD_6052.jpg')} durationInFrames={45}>
      <AbsoluteFill style={{justifyContent: 'flex-end', padding: 48}}>
        <h1 style={{color: 'white', fontSize: 56, fontFamily: 'sans-serif', textShadow: '0 2px 12px rgba(0,0,0,0.6)'}}>
          let's gooo!
        </h1>
      </AbsoluteFill>
    </SceneWithKenBurns>
  </Sequence>
    </AbsoluteFill>
  );
};

// total composition length (frames): 489
export const EVENT_REEL_DURATION_IN_FRAMES = 489;
export const EVENT_REEL_FPS = 30;
