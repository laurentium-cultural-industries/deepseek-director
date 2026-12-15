// Injected into web/app.mjs by the builder, using the original app's state and callbacks.
let desktop=null,key=''
if(location.protocol==='http:' && location.hostname==='127.0.0.1'){
 const supplied=new URLSearchParams(location.hash.slice(1)).get('owner')
 if(supplied && /^[a-f0-9]{64}$/.test(supplied)){
  sessionStorage.setItem('director.owner',supplied)
  window.history.replaceState(null,'',location.pathname+location.search)
 }
 key=sessionStorage.getItem('director.owner')||''
}
const pack=files=>zipSync(Object.fromEntries(Object.entries(files).map(([k,v])=>[k,strToU8(v)])))
const json=data=>JSON.stringify(data,null,2)+'\n'
async function request(route,data={}){
 if(!desktop || h!==desktop)throw Error('Open the project in the Director desktop workspace.')
 const r=await fetch('/director/'+route,{method:'POST',redirect:'error',headers:{'Content-Type':'application/json',authorization:'Bearer '+key},body:JSON.stringify(data)})
 if(!r.ok)throw Error((await r.json()).error.message)
 return route==='mix'?r.blob():r.json()
}
function currentCue(){
 const p=selected(),base=plans[p.template]
 const design=({'tpl-morphic-light':'morphic','tpl-morphic-dark':'morphic','tpl-modernize':'modernize','tpl-once':'once','tpl-shop-light':'shop','tpl-odyssey':'odyssey'})[p.style]||base.design
 return {...seed,art:art(catalog,p.style),selected:$('#director-skill').value,project:{...base,brief:p.brief,design,features:base.features.map(f=>f.replace(/[^a-zA-Z0-9._-]+/g,'-'))}}
}
async function handoff(){
 await save()
 const {project:p}=await call('export',{id:project.id})
 const checked=await call('check',{id:project.id})
 if(!checked.ok||checked.revision!==project.revision)throw Error('Reload the latest project first.')
 const tokens=lookup(catalog,'styles',p.style)?.tokens||{}
 const cue=currentCue()
 const note=['# '+p.title,p.brief,'Design system — '+(p.style||'Harness default'),'Selected skill — '+cue.selected,'Parts — '+p.parts.join(', '),...checked.steps.map((s,i)=>(i+1)+'. '+s),p.notes].join('\n\n')
 download('director-handoff.zip',pack({'project.json':json(p),'cue.json':json(cue),'tokens.json':json(tokens),'context.md':note,'check.json':json(checked)}))
}
function showPlayer(){
 if(!selected().brief.trim())throw Error(ui.missingBrief)
 const frame=node('iframe',null,'director-player')
 frame.sandbox='allow-scripts allow-downloads'
 frame.title='Director / Remotion'
 frame.srcdoc=player.replace(/(<script type="application\/json" id="cue">)[\s\S]*?(<\/script>)/,(_,open,end)=>open+json(currentCue()).replace(/</g,'\\u003c')+end)
 modal('Director / Remotion',frame)
}
async function prepareJob(){
 await save()
 const lane=node('select')
 const memory=node('select')
 memory.setAttribute('aria-label','Automatic memory')
 memory.add(new Option('Approved lessons','auto'))
 memory.add(new Option('No automatic memory','off'))
 lane.setAttribute('aria-label','Job type')
 for(const [v,t] of [['motion','Motion'],['web','Web design'],['code','Code']])lane.add(new Option(t,v))
 const url=node('input'); url.type='url';url.placeholder='https://…';url.hidden=true
 lane.onchange=()=>{url.hidden=lane.value!=='web'}
 const state=await request('status',ref())
 modal('Prepare a DeepSeek team',text(state.workspace||'Set DIRECTOR_WORKSPACE to your Git working directory and restart.'),row(lane,memory),url,
  text('Create a reviewable brief, source scaffold and Mix archive. Start the job separately after checking its scope.'),
  button('Prepare job',async()=>{
   const result=await request('prepare',{...ref(),lane:lane.value,url:lane.value==='web'?url.value:null,skill:$('#director-skill').value,memory:memory.value})
   const {mode,bytes,lessons}=result.memory
   const title=mode==='legacy'?'Prepared before memory tracking':[
    mode==='off'?'Automatic memory off':'Approved lessons',
    lessons.length+' lesson'+(lessons.length===1?'':'s'),bytes+' / 1024 bytes'
   ].join(' · ')
   const details=lessons.flatMap(({rule,counterexample})=>[text('Rule — '+rule),text('Exception — '+counterexample)])
   modal('Job prepared',text(result.brief),text(title),...details,code(result.start))
  },'primary'))
}
async function session(){
 await save()
 const state=await request('status',ref())
 if(!state.connected)return modal('Eve session',text('Launch Start-Eve.cmd and reopen Director, or configure EVE_BASE_URL for your own Eve server.'))
 const items=[text('Project revision '+project.revision+' · '+(state.revision?'Last sent revision '+state.revision:'New session'))]
 if(!state.revision||project.revision>state.revision){
  items.push(button('Review message',async()=>{
   const p=await request('preview',ref())
   modal('Send this revision to Eve?',text('Only this message goes to the configured Eve agent. Your provider may charge for the turn.'),code(p.message),
    button('Send revision '+p.revision,async()=>{
     const reply=await request('run',{...ref(),digest:p.digest})
     modal('Eve / '+reply.status,text(reply.reply||'Read session activity for pending interactions.'),button('Session activity',session))
    },'primary'))
  },'primary'))
 }
 if(state.revision){
  const refresh=async()=>{
   const info=await request('snapshot',ref())
   const reply=node('textarea',null,'director-answer')
   reply.placeholder='Ask Eve a follow-up'
   const ops=row(button('Refresh',refresh),button('New events',async()=>modal('Activity since last read',code(await request('observe',ref())),button('Session',session))),
    button('Compact',async()=>{await request('compact',ref());await refresh()}),
    button('End session',async()=>{if(confirm('End this Eve session?')){await request('end',ref());close()}}))
   if(info.turn)ops.append(button('Cancel turn',async()=>{await request('cancel',{...ref(),turn:info.turn});await refresh()}))
   const answer=button('Send follow-up',async()=>{if(reply.value.trim()){await request('send',{...ref(),message:reply.value});await refresh()}},'primary')
   modal('Eve session',ops,code(info.events),reply,answer)
   if(info.pending.length){
    const answers=node('textarea',null,'director-answer');answers.placeholder='Eve interaction answers as JSON'
    box.append(code(info.pending),answers,button('Submit answers',async()=>{await request('respond',{...ref(),answers:JSON.parse(answers.value)});await refresh()}))
   }
  }
  items.push(button('Resume session',refresh))
 }
 modal('Eve / '+project.title,...items)
}
function installDirector(){
 const bar=node('section');bar.id='director';bar.setAttribute('aria-label','Director')
 const skill=node('select');skill.id='director-skill';skill.setAttribute('aria-label','Direction skill')
 for(const s of seed.skills)skill.add(new Option(s.name,s.name))
 skill.value=localStorage.getItem('director.skill')||seed.selected
 if(!skill.value)skill.value=seed.selected
 skill.onchange=()=>localStorage.setItem('director.skill',skill.value)
 bar.append(node('strong','Director'),node('small',desktop?'Desktop workspace':'Offline edition'),skill,button('Motion preview',showPlayer),button('Handoff ↓',handoff))
 if(desktop)bar.append(button('Mix ZIP ↓',async()=>{await save();download('eve-mix.zip',await request('mix',ref()))}),
  button('Eve session',session),button('Prepare DeepSeek',prepareJob,'primary'))
 $('.desk').before(bar)
}
