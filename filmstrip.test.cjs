const fs=require('node:fs'), vm=require('node:vm'), assert=require('node:assert/strict');
const src=fs.readFileSync('filmstrip.js','utf8');
const fn=vm.runInNewContext(src+'\n;filmstrip',{}, {timeout:1000});
let cases=0;
function check(a,p,s){
  const b=Array.from(fn(Object.freeze(a),Object.freeze(p),s));
  const selected=new Set([a[0],a.at(-1)]);
  for(const pin of p) {
    if(selected.size>=s)break;
    selected.add(a.reduce((best,x)=>Math.abs(x-pin)<Math.abs(best-pin)?x:best));
  }
  while(selected.size<Math.min(a.length,s)){
    const score=x=>Math.min(...Array.from(selected,n=>Math.abs(x-n)));
    selected.add(a.reduce((b,x)=>score(x)>score(b)?x:b));
  }
  assert.deepEqual(b,[...selected].sort((a,b)=>a-b));
  cases++;
}
check([0,1,3,5,7,12],[6],4);
check([0],[9],16);
check([0,239],[0,6],2);
let seed=772;
const rand=n=>(seed=seed*16807%2147483647)%n;
for (let i=0;i<300;i++){
  let k=0;
  check(Array.from({length:1+rand(360)},()=>k+=1+rand(19)),
    Array.from({length:rand(7)},()=>rand(k+60)-30),2+rand(15));
}
console.log(cases+' filmstrip selections passed');
