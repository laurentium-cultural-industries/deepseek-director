import {useState} from 'react';
import {createRoot} from 'react-dom/client';
import {Player} from '@remotion/player';
import {fuzzyScore} from '@ui-sdk/core/text-match';
import {Toggle} from '@ui-sdk/react/toggle';
import {Button} from '@ui-sdk/react/button';
import {Cue,timing} from './contract.ts';
import {DirectorFilm} from './Sequence.tsx';

function save(name:string,value:unknown){
 const a=document.createElement('a');
 const url=URL.createObjectURL(new Blob([JSON.stringify(value,null,2)],{type:'application/json'}));
 a.href=url; a.download=name; a.click(); setTimeout(()=>URL.revokeObjectURL(url),1000)
}
export function Workbench({initial}:{initial:Cue}){
 const [cue,set]=useState(initial), [query,search]=useState('');
 const {project,skills,selected}=cue, {width,height,...clock}=timing(cue);
 const active=skills.find(s=>s.name===selected)!;
 const matches=skills.map(s=>({s,n:query?fuzzyScore(s.name,query):1})).filter(x=>x.n>0).sort((a,b)=>b.n-a.n);
 return <>
  <header><b>◩ &nbsp; Director</b><span>Eve Mix &nbsp; / &nbsp; {project.template}</span></header>
  <main><section>
   <small>01 &nbsp; / &nbsp; {clock.durationInFrames} FRAMES &nbsp; · &nbsp; {clock.fps} FPS</small>
   <h1>Sequence review</h1>
   <Player component={DirectorFilm} compositionWidth={width} compositionHeight={height}
     {...clock} controls inputProps={{cue}} style={{width:'100%'}}/>
   <p>{project.brief}</p>
   <label>Frames per feature &nbsp; <output>{cue.framesPerFeature}</output>
   <input type="range" min="30" max="300" step="1" value={cue.framesPerFeature}
      onChange={e=>set({...cue,framesPerFeature:+e.target.value})}/></label>
   <div className="actions">
    <Button onClick={()=>save('cue.json',Cue.parse(cue))}>Save cue</Button>
    <Button onClick={()=>save('project.json',project)}>Save Eve project</Button>
   </div>
  </section><aside><small>02 &nbsp; / &nbsp; SKILLS.SH · LOCAL</small><h2>{selected}</h2>
  <p>{active.summary.length>250 ? active.summary.slice(0,245).replace(/\s+\S*$/,'')+'…' : active.summary}</p>
  <input type="search" aria-label="Find skill" placeholder="Find a skill" value={query} onChange={e=>search(e.target.value)}/>
  <div className="skills">{matches.map(({s})=><Toggle key={s.name} pressed={selected===s.name}
    onPressedChange={pressed=>{if(pressed)set({...cue,selected:s.name})}}>{s.name}</Toggle>)}</div>
  {!matches.length&&<p>No matching installed skill</p>}
  <p>Selection travels in the cue. Review the skill before using it. This panel runs no agent.</p>
  </aside></main>
 </>
}
const raw=typeof document==='undefined'?null:document.getElementById('cue');
if(raw)createRoot(document.getElementById('root')!).render(<Workbench initial={Cue.parse(JSON.parse(raw.textContent!))}/>);
