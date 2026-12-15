// Run only after opening the agent's full source for review.
const fs=require('node:fs'), vm=require('node:vm'), assert=require('node:assert/strict'), crypto=require('node:crypto')
const source=fs.readFileSync('iris.js','utf8')
const blade=vm.runInNewContext(source+'\nblade',{}, {timeout:800})
const tau=2*Math.PI, radius=([x,y])=>Math.hypot(x,y)
let maxZ=0,seam=0,velocity=0,inner=[Infinity,0],rim=[Infinity,0],samples=0
function span(arr,x){arr[0]=Math.min(arr[0],x); arr[1]=Math.max(arr[1],x)}
function err(v,w){return Math.hypot(...v.map((x,i)=>x-w[i]))}
for(let f=0;f<240;f++)for(let i=0;i<64;i++){
 const a=i*tau/64,t=f/240
 let prev=0
 for(let k=0;k<=16;k++){
  const u=k/16,p=blade(a,u,t)
  assert(Array.isArray(p)&&p.length===3&&p.every(Number.isFinite))
  const r=radius(p)
  assert(r>prev,'folded radial profile');prev=r
  if(k===0)span(inner,r)
  if(k===16)span(rim,r)
  maxZ=Math.max(maxZ,Math.abs(p[2]))
  if(f===0){
    seam=Math.max(seam,err(p,blade(a,u,1)))
    const h=1e-5,d=t=>blade(a,u,t+h).map((x,j)=>(x-blade(a,u,t-h)[j])/(2*h))
    velocity=Math.max(velocity,err(d(0),d(1)))
  }
  if(i===0)seam=Math.max(seam,err(p,blade(tau,u,t)))
  samples++
 }
}
assert(inner[0]>=.13&&inner[1]<=.58&&inner[1]-inner[0]>.27,'aperture travel')
assert(rim[0]>=.83&&rim[1]<=1.07&&rim[1]-rim[0]>.10,'rim range')
assert(maxZ>.1&&maxZ<=.55&&seam<1e-10&&velocity<1e-6,'depth or loop')
console.log(JSON.stringify({samples,frames:240,blades:64,inner,rim,maxZ,seam,velocity,sha256:crypto.createHash('sha256').update(source).digest('hex')}))
