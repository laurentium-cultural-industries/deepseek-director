#!/usr/bin/env node
// Local technical checks. Only a reviewer can accept the design.
'use strict';
const fs = require('node:fs'), path = require('node:path'), crypto = require('node:crypto');
const args = process.argv.slice(2), get = key => args[args.indexOf(key)+1];
const widths = [390,768,1024,1280,1440,1920], themes = ['light','dark'];
if (!args.includes('--out') || !get('--out') || get('--out').startsWith('--')) {
  console.error('node web.cjs URL --out NEWDIR [--selector CSS] [--playwright PATH]');
  process.exit(2);
}
const out = path.resolve(get('--out'));
fs.mkdirSync(path.dirname(out), {recursive:true});
fs.mkdirSync(out); // Refuse to overwrite existing evidence.
const file = name => path.join(out,name), sha = b => crypto.createHash('sha256').update(b).digest('hex');
const options = {}, report = {
  ok:false, url:null, started:new Date().toISOString(), widths,themes, failures:[],captures:[], checks:[],
  limits:[
    'Fresh unsigned browser. Login detection is heuristic. Verify the intended page and each theme visually.',
    'First viewport only. Inspect lower sections, interaction order, active states, zoom, real touch and devices separately.',
    'Contrast samples cover plain opaque text and backgrounds only. Check images, glass, focus indicators, icons and controls by eye.',
    'Reduced motion checks cover observed browser animations. Inspect canvas, video, WebGL and scripted movement separately.',
    'The operator must inspect every capture. This report cannot approve design or replace native project gates.'
  ]
};
const save = () => fs.writeFileSync(file('web.json'), JSON.stringify(report,null,2)+'\n');
save();
process.env.TMP = process.env.TEMP = process.env.TMPDIR = out;
const clean = msg => String(msg).replace(/https?:\/\/[^\s"']+/g,'[url]').replace(/(Bearer\s+)\S+/ig,'$1[hidden]').slice(0,230);
const fail = msg => report.failures.push(clean(msg));
function measure() {
  const root=document.documentElement, body=document.body;
  const visible=el=>{
    const r=el.getBoundingClientRect(), c=getComputedStyle(el);
    return r.width>0 && r.height>0 && c.visibility==='visible' && c.opacity!=='0';
  };
  const light = rgb => rgb.map(n=>n/255).map(v=>v<=.04045?v/12.92:((v+.055)/1.055)**2.4)
    .reduce((s,n,i)=>s+n*[.2126,.7152,.0722][i],0);
  const rgb = col => /^rgb\(\d+, \d+, \d+\)$/.test(col) ? col.match(/\d+/g).map(Number) : null;
  const tag = el => el.tagName.toLowerCase()+'@'+Math.round(el.getBoundingClientRect().top+scrollY);
  const stats={sampled:0,unknown:0,low:[],small:[],smallTargets:[]};
  for (const el of body.querySelectorAll('*')) {
    if (!Array.from(el.childNodes).some(n=>n.nodeType===3 && n.textContent.trim()) || !visible(el)) continue;
    const c=getComputedStyle(el), size=parseFloat(c.fontSize);
    if(size<12 && stats.small.length<15) stats.small.push([tag(el),size]);
    let bg=null,fg=rgb(c.color),uncertain=false;
    for(let p=el;p;p=p.parentElement) {
      const a=getComputedStyle(p);
      if (+a.opacity!==1 || a.mixBlendMode!=='normal' || a.filter!=='none' || a.transform!=='none') uncertain=true;
      if(!bg && a.backgroundImage!=='none') uncertain=true;
      if(!bg && a.backgroundColor!=='rgba(0, 0, 0, 0)' && !(bg=rgb(a.backgroundColor))) uncertain=true;
    }
    if(uncertain || !bg || !fg){stats.unknown++;continue;}
    stats.sampled++;
    const x=light(fg),y=light(bg),ratio=(Math.max(x,y)+.05)/(Math.min(x,y)+.05);
    if(ratio<((size>=24 || (size>=18.667 && +c.fontWeight>=700))?3:4.5) && stats.low.length<15)
      stats.low.push([tag(el),Number(ratio.toFixed(2))]);
  }
  for(const el of body.querySelectorAll('button,input:not([type=hidden]),select,textarea,[role=button]')){
    const r=el.getBoundingClientRect();
    if(innerWidth<=1024 && visible(el) && Math.min(r.width,r.height)<44 && stats.smallTargets.length<15)
      stats.smallTargets.push([tag(el),Math.round(r.width),Math.round(r.height)]);
  }
  const text=body.innerText.trim();
  return {viewport:innerWidth,overflow:Math.max(0,root.scrollWidth,body.scrollWidth)-innerWidth,
    empty:!text&&!Array.from(body.querySelectorAll('canvas,svg,img,video')).some(visible),
    auth:!!document.querySelector('input[type=password]') ||
      /^(?:sign in required|authentication required|log in to continue|sign in to continue|log in to vercel|vercel authentication)/i.test(text) ||
      /(?:sign in|log in|authentication required|unauthorized|access denied|just a moment)/i.test(document.title) ||
      /\/(?:auth|login|signin|sign-in)(?:\/|$)/i.test(location.pathname),
    scheme:matchMedia('(prefers-color-scheme: dark)').matches?'dark':'light',
    missingImages:Array.from(document.images).filter(i=>i.complete && !i.naturalWidth && visible(i)).length,
    textChecks:stats};
}
async function inspect(browser, width, theme, targetURL) {
  const id=width+'-'+theme, height=width===390?844:900, row={id,width,height,theme,errors:[]};
  report.checks.push(row);
  const ctx=await browser.newContext({viewport:{width,height},colorScheme:theme,reducedMotion:'no-preference',
    isMobile:width===390,hasTouch:width<=1024,acceptDownloads:false,serviceWorkers:'block'});
  try{
    const page=await ctx.newPage();
    page.setDefaultTimeout(6500);
    const error = msg => { if(row.errors.length<8) row.errors.push(clean(msg)); };
    page.on('pageerror',()=>error('Unhandled page error'));
    page.on('console',m=>{if(m.type()==='error')error('Browser console error');});
    page.on('dialog',d=>{error('Unexpected dialog');d.dismiss().catch(()=>{});});
    page.on('response',r=>{if(r.status()>=400)error('HTTP '+r.status()+' '+r.request().resourceType());});
    page.on('requestfailed',r=>{if(r.failure()?.errorText!=='net::ERR_ABORTED')error('Request failed '+r.resourceType());});
    await ctx.route('**/*',route=>['GET','HEAD','OPTIONS'].includes(route.request().method()) ?
      route.continue() : route.abort());
    if(ctx.routeWebSocket) await ctx.routeWebSocket('**/*',ws=>ws.close());
    const res=await page.goto(targetURL.href,{waitUntil:'domcontentloaded',timeout:16000});
    row.status=res?.status()??null;
    if(!res?.ok())fail(id+' failed navigation status '+row.status);
    await page.evaluate(()=>Promise.race([document.fonts.ready.then(()=>true),new Promise(r=>setTimeout(()=>r(false),4000))]))
      .then(ready=>{if(!ready)fail(id+' font readiness timeout');});
    await page.waitForTimeout(600);
    // Compare the entire route after client-side navigation. Keep URL parameters
    // and unexpected redirect targets out of the diagnostic report.
    if(page.url()!==targetURL.href)fail(id+' unexpected route');
    else {
      row.landed=report.url;
      if(report.routeSha256)row.routeSha256=report.routeSha256;
    }
    Object.assign(row,await page.evaluate(measure));
    if(row.auth)fail(id+' possible authentication barrier');
    if(row.empty)fail(id+' empty document');
    if(row.overflow>0 || row.viewport!==width)fail(id+' width/overflow');
    if(row.scheme!==theme)fail(id+' media scheme mismatch');
    if(row.missingImages)fail(id+' missing images');
    if(row.textChecks.low.length)fail(id+' suspected low text contrast');
    if(row.textChecks.small.length)fail(id+' suspected sub-12px text');
    if(row.textChecks.smallTargets.length)fail(id+' suspected sub-44px targets');
    async function shoot(state){
      const name=id+'-'+state+'.png';
      const bytes=await page.screenshot({path:file(name),timeout:9500});
      if(!bytes.length)throw Error('Empty screenshot');
      report.captures.push({file:name,width,height,theme,state,sha256:sha(bytes),bytes:bytes.length});
    }
    await shoot('initial');
    if(row.auth || !res?.ok() || row.empty)return;
    if(options.selector){
      const target=page.locator(options.selector);
      await target.waitFor({state:'visible'});
      if(width>1024){await target.hover();await shoot('hover');await page.mouse.move(0,0);}
      await target.focus();
      if(!await target.evaluate(el=>el===document.activeElement))fail(id+' target did not gain focus');
      await shoot('focus');
    }
    await page.emulateMedia({reducedMotion:'reduce'});
    await page.waitForTimeout(460);
    row.reduced=await page.evaluate(()=>({
      active:matchMedia('(prefers-reduced-motion: reduce)').matches,
      looping:document.getAnimations().filter(a=>a.playState==='running' && a.effect?.getTiming().iterations===Infinity).length,
      overflow:Math.max(document.documentElement.scrollWidth,document.body.scrollWidth)-innerWidth
    }));
    if(!row.reduced.active || row.reduced.looping || row.reduced.overflow>0)fail(id+' reduced motion check');
    if(width===390||width===1440)await shoot('reduced');
  } finally {
    if(row.errors.length)fail(id+' browser errors, see checks');
    await ctx.close();
  }
}
(async()=>{
  const url=new URL(args[0]);
  if(!['http:','https:'].includes(url.protocol)||url.username||url.password)throw Error('Use an HTTP(S) page without credentials');
  report.url=url.origin+url.pathname;
  if(url.href!==report.url)report.routeSha256=sha(args[0]);
  for(let i=1;i<args.length;i+=2){
    const k=args[i];
    if(!['--out','--selector','--playwright'].includes(k) || !args[i+1] || Object.hasOwn(options,k.slice(2)))throw Error('Invalid argument '+k);
    options[k.slice(2)]=args[i+1];
  }
  report.selector=options.selector||null;
  const modulePath=options.playwright?path.resolve(options.playwright):(()=>{
    try{return require.resolve('playwright',{paths:[path.join(__dirname,'.runtime'),__dirname]});}
    catch{return 'D:/verstak/node_modules/playwright';}
  })();
  const {chromium}=require(modulePath);
  const browser=await chromium.launch({channel:'msedge',headless:true,downloadsPath:out});
  try{
    report.browser=browser.version();
    for(const width of widths)for(const theme of themes){
      try{await inspect(browser,width,theme,url);}catch(e){
        fail(width+'-'+theme+' '+(report.routeSha256?'Page inspection failed':e.message));
      }
      save();
      if(report.checks.at(-1)?.auth){fail('Stopped at login barrier');return;}
    }
  } finally { await browser.close(); }
  if(report.captures.filter(c=>c.state==='initial').length!==widths.length*themes.length)fail('Incomplete matrix');
  for(const c of report.captures)if(sha(fs.readFileSync(file(c.file)))!==c.sha256)fail('Changed '+c.file);
  report.ok=report.failures.length===0;
})().catch(e=>fail(e.message)).finally(()=>{
  report.finished=new Date().toISOString();save();
  console.log(JSON.stringify({ok:report.ok,report:file('web.json'),captures:report.captures.length,failures:report.failures.length}));
  process.exitCode=report.ok?0:1;
});
