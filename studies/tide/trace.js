'use strict'
const q=s=>document.querySelector(s), c=q('canvas'), g=c.getContext('2d',{alpha:false,willReadFrequently:true})
const tabs=[...document.querySelectorAll('nav button')], names=['Phase','Fold','Drift','Tide']
const sn=Math.sin, cs=Math.cos, tau=2*Math.PI, mix=(a,b,t)=>a+(b-a)*t
const sat=x=>Math.max(0,Math.min(x,1)), smooth=x=>(x=sat(x),x*x*(3-2*x))
const fade=(f,a,b)=>smooth((f-a)/(b-a))
let W,H,dpr,portrait,anchors,shade,noise,seed=1729
function random(){seed=(1664525*seed+1013904223)>>>0;return seed/4294967296}
const dust=Array.from({length:1300},()=>[random(),random(),random(),random()])
function resize(){
  W=innerWidth; H=innerHeight; portrait=W/H<=.9; dpr=Math.min(2,devicePixelRatio)
  c.width=W*dpr;c.height=H*dpr;g.setTransform(dpr,0,0,dpr,0,0)
  anchors=tabs.map(el=>{const b=el.getBoundingClientRect();return [b.left,b.bottom+1,b.width]})
  const x=portrait?W*.55:W*.71, y=portrait?H*.345:H*.485, r=portrait?W*.86:W*.55
  shade=g.createRadialGradient(x,y,0,x,y,r)
  shade.addColorStop(0,'#111d2b');shade.addColorStop(.45,'#080f19');shade.addColorStop(1,'#020406')
  seed=71
  const tex=document.createElement('canvas');tex.width=tex.height=200
  const t=tex.getContext('2d'), pixels=t.createImageData(200,200)
  for(let i=0;i<pixels.data.length;i+=4){const v=random()*7;pixels.data.set([v,v,v,255],i)}
  t.putImageData(pixels,0,0);noise=g.createPattern(tex,'repeat')
}
let active=-1
function label(id) {
 if(active===id)return
 active=id;q('h1').textContent=names[id];q('h1').classList.toggle('tide',id===3);q('#count').textContent='0'+(id+1)+' / 04'
 tabs.forEach((b,j)=>b.setAttribute('aria-pressed',j===id))
}
function surface(t,w,p,study) {
 const a=t*2+.15*sn(p), b=3*t+.58*sn(p), side=w*(.48+.16*cs(4*t+p))
 let x,y,z
 if(!study){
  const r=1.16+.52*cs(b)+side*cs(2*t+.56*sn(p))
  x=r*cs(a); y=r*sn(a); z=.82*sn(b)+side*sn(2*t+.56*sn(p))
 } else if(study===1) {
  x=1.54*sn(t)+side*cs(3*t+p)
  y=1.04*sn(2*t+.25*cs(p))+side*sn(3*t+p)
  z=.86*cs(t)+.52*cs(3*t)+side
 } else if(study===3) {
  // A crest cut through a sheet. Refraction shifts the near lip before the far lip.
  const u=t/tau, v=sn(p+w*.72), h=cs(p+w), a=1.27+u*(8.16+.43*v+.44*w)
  const r=(1.73+.48*w+.13*h)*(1-u)**1.2+.115
  const fan=(1-u)**7, wave=sn(t*2+p+w*.56)
  x=.27+r*cs(a)-fan*(3.44+.24*w)+.18*v+.23*w
  y=.03+r*sn(a)-.41*fan+.24*w*cs(t+p)+.16*wave
  z=.68*w+.22*cs(a+p)*r+.38*sn(t*1.5+p)
 } else {
  const r=1.27+.27*sn(5*t+p)+side*sn(3*t)
  x=r*cs(t); y=r*sn(t); z=.67*cs(4*t+.3*sn(p))+side*cs(3*t)
 }
 return [x,y,z]
}
const N=288,M=126
function paint(frame,id=0,from=id,blend=1){
 const f=Math.max(0,frame), t=f<90?90-(90-f)**2/126:f<=95?90:f<=105?90+(f-95)**2/20:f-10
 const p=((t-90)%360)*tau/360+.2, zoom=1+1.12*(1-fade(f,0,78))
 const cx=W*(portrait?.54:.717)-W*.10*(zoom-1),cy=H*(portrait?.339:.484)
 let R=zoom*(portrait?Math.min(W*.246,H*.13):Math.min(H*.236,W*.155))
 const ax=.42+.48*sn(p), ay=-.41+.29*cs(2*p), az=-.36+.21*sn(p)
 const tide=mix(+(from===3),+(id===3),blend)
 const rx=mix(ax,.14*sn(p),tide),ry=mix(ay,.16*cs(p),tide),rz=mix(az,-.22+.12*sn(p),tide)
 const A=cs(rx),B=sn(rx),C=cs(ry),D=sn(ry),E=cs(rz),F=sn(rz)
 g.fillStyle=shade;g.fillRect(0,0,W,H)
 g.globalCompositeOperation='lighter'
 for(const [u,v,h,k] of dust){
  g.fillStyle='rgba(152,199,255,'+(.17*k*k*(1+sn(p+u*14)))+')'
  g.fillRect((u+.03*sn(p+h*6))*W,(v+.03*cs(p+h*7))*H,h*1.45,h*1.45)
 }
 const paths=[]
 for(let i=0;i<=N;i++){
  let phase=i*tau/N
  let v=surface(phase,-1,p,id),u=surface(phase,1,p,id)
  if(from!==id&&blend<1){
    const a=surface(phase,-1,p,from),b=surface(phase,1,p,from)
    for(let j=0;j<3;j++){v[j]=mix(a[j],v[j],blend);u[j]=mix(b[j],u[j],blend)}
  }
  const project=([x,y,z])=>{
    const a=y*A-z*B,b=y*B+z*A,d=x*C+b*D
    return [d*E-a*F,d*F+a*E,b*C-x*D]
  }
  paths.push([project(v),project(u)])
 }
 let xMax=0,yMax=0
 for(const pair of paths)for(const [x,y,z] of pair){
  xMax=Math.max(xMax,-x*6.1/(6.1+z));yMax=Math.max(yMax,Math.abs(y)*6.1/(6.1+z))
 }
 R=Math.min(R,zoom*H*(portrait?.195:.427)/yMax,zoom*W*(portrait?.525:.292)/xMax)
 function pos(i,k){
  if(tide){
    const a=i*tau/N
    k+=tide*sn(Math.PI*k)*(.27*sn(1.5*a+p+3.8*k)+.1*sn(4*a+2*p-2*k))
  }
  const [v,u]=paths[i],scale=R*6.1/(6.1+mix(v[2],u[2],k))
  return [cx+scale*mix(v[0],u[0],k),cy+scale*mix(v[1],u[1],k)]
 }
 const unit=Math.max(1,Math.min(W,H)/850)
 for(let n=0;n<M;n++){
  const u=n/(M-1),k=.5-.5*cs(Math.PI*u)
  const high=(n%21===0||n===M-1)
  let a=.032+.03*cs(28*u+p)+.032*(1+sn(77*u-2*p))+.036*(1+sn(4*u+p))
  g.strokeStyle='rgba(157,201,255,'+(high?.54:a)+')'
  g.lineWidth=(high?1.1:.72)*unit
  g.beginPath()
  for(let i=0;i<=N;i++){
   const [x,y]=pos(i,k+.018*sn(i*tau/N*4+u*14+p))
   g.lineTo(x,y)
  }
  g.stroke()
 }
 for(const [u,v,h,k] of dust){
  const [x,y]=pos(Math.round(N*u),v)
  const a=Math.pow(.5+.5*cs(u*37+p*2),2)*h
  g.fillStyle='rgba(200,227,255,'+a+')'
  g.fillRect(x+(v-.5)*k*R*.3,y+(h-.5)*k*R*.48,1.05*unit,1.05*unit)
 }
 g.fillStyle=noise;g.globalAlpha=.62;g.fillRect(0,0,W,H);g.globalAlpha=1
 g.globalCompositeOperation='source-over'
 const ux=blend*anchors[id][0]+(1-blend)*anchors[from][0],uy=anchors[id][1],span=anchors[id][2]
 const angle=N*(.03+.36*fade(f,12,82)), lo=Math.floor(angle)
 const point=pos(lo,.92).map((v,j)=>mix(v,pos(lo+1,.92)[j],angle-lo))
 // The live contour unspools from a bright point into the common control baseline.
 const flight=fade(f,34,90), appear=fade(f,10,27)
 const tail=sat((flight-.10)/.90), settle=1-flight
 const endX=mix(point[0],ux,flight**1.35),endY=mix(point[1],uy,1-(1-flight)**2.5)
 const startX=mix(point[0],ux+span,tail*tail),startY=mix(point[1],uy,tail)
 g.globalCompositeOperation='lighter';g.globalAlpha=appear
 g.beginPath();g.moveTo(startX,startY)
 g.bezierCurveTo(startX-W*.19*settle,startY+H*.34*settle,endX+W*.28*settle,endY,endX,endY)
 g.lineWidth=1.8*unit;g.strokeStyle='#b6dfff';g.stroke()
 if(f<90){
   let r=(4+18*settle)*unit
   let light=g.createRadialGradient(endX,endY,0,endX,endY,r)
   light.addColorStop(0,'#f6fcff');light.addColorStop(.14,'#7abaeeaa');light.addColorStop(1,'#2a7af200')
   g.fillStyle=light;g.globalAlpha=appear*fade(f,90,80)
   g.fillRect(endX-r,endY-r,r*2,r*2)
 }
 g.globalCompositeOperation='source-over';g.globalAlpha=1
 const next=blend>=.5?id:from;label(next)
 const move=1-fade(f,16,69),sty=q('section').style
 sty.transform='translateY(-50%) translateX('+(-move*W*.04)+'px)'
 sty.opacity=(1-move)*(1-4*blend*(1-blend))
 q('aside').style.opacity=fade(f,48,82)
 q('header').style.opacity=fade(f,97,115); q('.actions').style.opacity=fade(f,97,115)
 q('nav').style.opacity=fade(f,58,88)
 for(const el of [q('header'),q('nav'),q('.actions')])el.inert=Number(el.style.opacity)<.01
 return {frame:f,study:names[next],time:t,x:endX,y:endY,tailX:startX,tailY:startY,width:span,baseline:[ux,uy],hold:f>=90&&f<=95}
}
let id=0,from=0,elapsed=0,paused=false,seeked=true,start=0,blendStart=-100,prior=-1
const query=new URLSearchParams(location.search), reduced=matchMedia('(prefers-reduced-motion: reduce)')
function seek(frame,record=3){
 seeked=true;id=from=Math.min(3,Math.max(0,Number.isFinite(+record)?Math.floor(record):3)); elapsed=Math.max(0,Math.floor(frame));blendStart=-100
 return paint(elapsed,id)
}
function tick(now){
 if(!seeked&&!paused){
  elapsed=(now-start)*.03
  const f=Math.floor(elapsed)
  if(f!==prior){paint(f,id,from,fade(elapsed-blendStart,0,25));prior=f}
 }
 requestAnimationFrame(tick)
}
function run(f){
 elapsed=f;start=performance.now()-f/.03;prior=-1;seeked=false;paused=false
 q('#pause').setAttribute('aria-pressed','false');q('#pause').setAttribute('aria-label','Pause motion')
}
function toggle(){
 if(paused||seeked)return run(elapsed)
 paused=true;q('#pause').setAttribute('aria-pressed','true');q('#pause').setAttribute('aria-label','Play motion')
}
function switchTo(n){
 if(n===id)return
 from=id;id=n
 if(paused||seeked){seek(Math.max(120,elapsed),id);return}
 if(elapsed<116)run(116)
 blendStart=elapsed
}
tabs.forEach((b,i)=>b.onclick=()=>switchTo(i))
q('#again').onclick=()=>{from=id;blendStart=-100;run(0)}
q('#pause').onclick=toggle
q('#info').onclick=()=>q('dialog').showModal()
q('#close').onclick=()=>q('dialog').close()
addEventListener('keydown',e=>{
 if(q('dialog').open)return
 if(e.key==='ArrowRight'||e.key==='ArrowLeft'){
  e.preventDefault();switchTo((id+(e.key==='ArrowRight'?1:3))%4)
  if(tabs.includes(e.target))tabs[id].focus()
 }
 if(e.code==='Space'&&e.target.tagName!=='BUTTON'){e.preventDefault();toggle()}
})
addEventListener('resize',()=>{resize();paint(Math.floor(elapsed),id)})
reduced.addEventListener('change',e=>{if(e.matches){run(120);toggle();paint(120,id)}})
document.fonts.ready.then(()=>{
 resize()
 window.trace={seek,fps:30,hold:[90,95],frames:150}
 seek(Number(query.get('frame')??(reduced.matches?120:0)),Number(query.get('record')??3))
 if(!query.has('frame')){
  run(elapsed)
  if(reduced.matches)toggle()
 }
 requestAnimationFrame(tick)
})
