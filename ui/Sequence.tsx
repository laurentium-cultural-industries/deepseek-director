import {AbsoluteFill,Composition,interpolate,useCurrentFrame} from 'remotion';
import {Cue,timing} from './contract.ts';

export function DirectorFilm({cue}: {cue:Cue}) {
  const frame=useCurrentFrame(), count=cue.project.features.length;
  const i=Math.min(count-1,Math.floor(frame/cue.framesPerFeature));
  const phase=(frame%cue.framesPerFeature)/cue.framesPerFeature;
  const ease=1-Math.pow(1-Math.min(1,phase*3),4);
  const label=cue.project.features[i];
  const {system,background,foreground,accent}=cue.art??{system:'',background:'#101112',foreground:'#ffffff',accent:'#36e6cf'};
  return <AbsoluteFill data-frame={frame} data-system={system} style={{background,color:foreground,fontFamily:'Geist,Arial,sans-serif',padding:'58px 64px 116px',overflow:'hidden'}}>
    <div style={{fontSize:25,fontWeight:550,display:'flex',justifyContent:'space-between'}}>
      <span>Director / {cue.project.template.slice(0,36)}</span>
      <span> {String(i+1).padStart(2,'0')} / {String(count).padStart(2,'0')}</span>
    </div>
    <svg width={1152} height={230} style={{marginTop:49}} viewBox="0 0 1152 230">
      {Array.from({length:96},(_,j)=>{
        const x=j*12+4, d=(j/96-phase)*7;
        const h=8+Math.exp(-d*d/2)*(92+115*Math.pow(Math.cos(j*.29+frame*.065),2));
        return <rect key={j} x={x} y={(230-h)/2} width="6" height={h} fill={j/96<phase?accent:foreground}/>
      })}
    </svg>
    <div style={{fontSize:Math.min(110,Math.floor(1150/label.length)),whiteSpace:'nowrap',fontWeight:650,letterSpacing:'-.05em',transform:'translateY('+interpolate(ease,[0,1],[29,0])+'px)',opacity:.86+.14*ease}}>{label}</div>
    <div style={{marginTop:'auto',fontSize:25}}>Skill / {cue.selected.slice(0,42)} {system && ' · '+system.slice(0,32)}</div>
    <div style={{display:'flex',gap:7,marginTop:22}}>{cue.project.features.map((_,j)=><div key={j} style={{height:6,flex:1,background:j<=i?accent:foreground,opacity:j<=i?1:.25}}/>)}</div>
  </AbsoluteFill>
}
export function DirectorRoot({cue}: {cue:Cue}){
  return <Composition id="DirectorCue" component={DirectorFilm} {...timing(cue)} defaultProps={{cue}} calculateMetadata={({props})=>timing(Cue.parse(props.cue))}/>;
}
