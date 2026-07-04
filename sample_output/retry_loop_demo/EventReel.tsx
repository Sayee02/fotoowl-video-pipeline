// Fix applied: ERROR: staticFile() references 'MISSING_DSC_7254.jpg' which was not found in ./images.
SUGGESTED FIX SNIPPET:
// Error: 'Content not found for staticFile()' usually means the path is
// relative to the /public directory, not the project root. Fix: move
// images into /public/photos and reference as staticFile('photos/x.jpg').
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
      
  <Sequence from={0} durationInFrames={162} name="scene_00">
    <SceneWithKenBurns src={staticFile('images/DSC_6805.jpg')} durationInFrames={162}>
      <AbsoluteFill style={{justifyContent: 'flex-end', padding: 48}}>
        <h1 style={{color: 'white', fontSize: 56, fontFamily: 'sans-serif', textShadow: '0 2px 12px rgba(0,0,0,0.6)'}}>
          forever begins here
        </h1>
      </AbsoluteFill>
    </SceneWithKenBurns>
  </Sequence>
  <Sequence from={162} durationInFrames={162} name="scene_01">
    <SceneWithKenBurns src={staticFile('images/DSC_6588.jpg')} durationInFrames={162}>
      <AbsoluteFill style={{justifyContent: 'flex-end', padding: 48}}>
        <h1 style={{color: 'white', fontSize: 56, fontFamily: 'sans-serif', textShadow: '0 2px 12px rgba(0,0,0,0.6)'}}>
          a moment to remember
        </h1>
      </AbsoluteFill>
    </SceneWithKenBurns>
  </Sequence>
  <Sequence from={324} durationInFrames={162} name="scene_02">
    <SceneWithKenBurns src={staticFile('images/DSC_7254.jpg')} durationInFrames={162}>
      <AbsoluteFill style={{justifyContent: 'flex-end', padding: 48}}>
        <h1 style={{color: 'white', fontSize: 56, fontFamily: 'sans-serif', textShadow: '0 2px 12px rgba(0,0,0,0.6)'}}>
          love, quietly
        </h1>
      </AbsoluteFill>
    </SceneWithKenBurns>
  </Sequence>
  <Sequence from={486} durationInFrames={162} name="scene_03">
    <SceneWithKenBurns src={staticFile('images/DSC_6701.jpg')} durationInFrames={162}>
      <AbsoluteFill style={{justifyContent: 'flex-end', padding: 48}}>
        <h1 style={{color: 'white', fontSize: 56, fontFamily: 'sans-serif', textShadow: '0 2px 12px rgba(0,0,0,0.6)'}}>
          and so it begins
        </h1>
      </AbsoluteFill>
    </SceneWithKenBurns>
  </Sequence>
  <Sequence from={648} durationInFrames={162} name="scene_04">
    <SceneWithKenBurns src={staticFile('images/DSC_6635.jpg')} durationInFrames={162}>
      <AbsoluteFill style={{justifyContent: 'flex-end', padding: 48}}>
        <h1 style={{color: 'white', fontSize: 56, fontFamily: 'sans-serif', textShadow: '0 2px 12px rgba(0,0,0,0.6)'}}>
          forever begins here
        </h1>
      </AbsoluteFill>
    </SceneWithKenBurns>
  </Sequence>
  <Sequence from={810} durationInFrames={162} name="scene_05">
    <SceneWithKenBurns src={staticFile('images/AHD_6020.jpg')} durationInFrames={162}>
      <AbsoluteFill style={{justifyContent: 'flex-end', padding: 48}}>
        <h1 style={{color: 'white', fontSize: 56, fontFamily: 'sans-serif', textShadow: '0 2px 12px rgba(0,0,0,0.6)'}}>
          a moment to remember
        </h1>
      </AbsoluteFill>
    </SceneWithKenBurns>
  </Sequence>
    </AbsoluteFill>
  );
};

// total composition length (frames): 1002
export const EVENT_REEL_DURATION_IN_FRAMES = 1002;
export const EVENT_REEL_FPS = 30;
