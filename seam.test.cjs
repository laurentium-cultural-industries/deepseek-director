// Run with Node and Playwright in the directory containing seam.js.
const fs=require('node:fs'),assert=require('node:assert/strict');
const pw=require(process.env.PLAYWRIGHT||'playwright');
(async()=>{
const b=await pw.chromium.launch(process.env.CHROME?{executablePath:process.env.CHROME}:{channel:'msedge'});
try{
for(const width of [320,1440]) {
const p=await b.newPage({viewport:{width,height:940}});
p.setDefaultTimeout(12000);
const errors=[];p.on('pageerror',e=>errors.push(String(e)));
await p.setContent('<style>body{margin:0}#stage{width:100%;aspect-ratio:16/10;position:relative;background:black}</style><main id="stage"></main>');
await p.addScriptTag({content:fs.readFileSync('seam.js','utf8')});
await p.evaluate(()=>{
const pic=c=>'data:image/svg+xml,'+encodeURIComponent('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 160 100"><rect width="160" height="100" fill="'+c+'"/></svg>');
window.clearSeam=mountSeam(document.getElementById('stage'),pic('#405bb4'),pic('#db5b31'),239);
});
const range=p.locator('input[type=range]');
assert.equal(await p.locator('#stage img').count(),2);
assert.equal(await range.inputValue(),'50');
await range.press('ArrowLeft');assert(+await range.inputValue()<50);
for(const [key,value] of [['Home',0],['End',100]]){
 await range.press(key);assert.equal(await range.inputValue(),String(value));assert(await p.evaluate(()=>document.body.scrollWidth<=innerWidth));
}
await p.mouse.move(width*.4,width*.3);await p.mouse.down();await p.mouse.move(width*.22,width*.32,{steps:7});await p.mouse.up();
assert(Math.abs(+await range.inputValue()-22)<5,'drag');
await p.waitForTimeout(380);
await p.mouse.dblclick(width*.5,width*.3);assert.equal(await range.inputValue(),'50');
await p.evaluate(()=>window.clearSeam());assert.equal(await p.locator('#stage > *').count(),0);
assert.deepEqual(errors,[]);await p.close();console.log(width+'px mounted, stepped, dragged, reset and removed');
}
}finally{await b.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
