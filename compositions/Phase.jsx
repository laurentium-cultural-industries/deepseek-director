import React from 'react';
import {Composition, registerRoot, useCurrentFrame, useVideoConfig} from 'remotion';
import '@fontsource-variable/geist/index.css';
import './phase.js';
const Phase = () => {
  const phase = useCurrentFrame()/useVideoConfig().durationInFrames;
  return <div dangerouslySetInnerHTML={{__html:globalThis.phasePortrait(phase).replace('Geist,sans-serif', 'Geist Variable,sans-serif')}}/>;
};
registerRoot(() => <Composition id="Phase" component={Phase} durationInFrames={120} fps={30} width={960} height={540}/>);
