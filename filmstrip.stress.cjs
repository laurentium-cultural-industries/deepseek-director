const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict');
const src=fs.readFileSync('filmstrip.js','utf8');
const fn=vm.runInNewContext(src+'\n;filmstrip',{}, {timeout:1000});
vm.runInNewContext(src+'\n;filmstrip([0,0,0,0,0,6,6,6,8], [0,5], 9)',{}, {timeout:250});
function oracle(frames,pins,slots) {
 const a=Array.from(new Set(frames)).sort((a,b)=>a-b);
 const k=Math.max(0,Math.min(a.length,Math.floor(slots)));
 if(k<2)return a.slice(0,k);
 let seen=new Set([a[0],a.at(-1)]);
 for(let p of pins) {
   if(seen.size>=k)break;
   seen.add(a.reduce((b,x)=>Math.abs(x-p)<Math.abs(b-p)?x:b));
 }
 while(seen.size<k){
   const score=x=>Math.min(...Array.from(seen,y=>Math.abs(y-x)));
   seen.add(a.reduce((b,x)=>score(x)>score(b)?x:b));
 }
 return [...seen].sort((a,b)=>a-b);
}
let n=0;
function check(a,p,s) {
 const want=oracle(a,p,s);
 const got=Array.from(fn(Object.freeze(a),Object.freeze(p),s));
 assert.deepEqual(got,want);n++;
}
check([],[],3);check([0,5],[2],0); check([1,3],[],1);check([0,1,3,5,7,12],[6],4);
check([100,1,0,100,4,1],[2.5],6);check([2,1,0,7],[1.5],3);
let seed=1937;
const rand=n=>(seed=seed*16807%2147483647)%n;
for(let i=0;i<3000;i++)check(Array.from({length:rand(54)},()=>rand(26)),Array.from({length:rand(8)},()=>rand(70)*.5-5),rand(21));
let a=Array.from({length:120000},(_,i)=>i%24000);
const t=Date.now(),r=fn(a,[23,3456,22222],2400);
assert.equal(r.length,2400); assert.equal(new Set(r).size,2400);assert.ok(r.includes(22222));
console.log(n+' matched the oracle. 120,000 inputs, 2,400 slots in '+(Date.now()-t)+' ms');
