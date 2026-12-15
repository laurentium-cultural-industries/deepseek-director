// Node 24. Only generated files in .creative/ui. Read the prebuilt local Eve kit.
import fs from 'node:fs';
import path from 'node:path';
import {createHash} from 'node:crypto';
import {pathToFileURL} from 'node:url';
import {createRequire} from 'node:module';
import assert from 'node:assert/strict';
const src=import.meta.dirname, out=path.resolve(src,'../.creative/ui');
const repo=process.env.VERSTAK_ROOT||'D:/verstak';
const eve=path.resolve(process.env.EVE_KIT||path.join(out,'../eve/tools/eve'));
const engines=path.resolve(out,'../engines/node_modules');
const json=f=>JSON.parse(fs.readFileSync(f,'utf8').replace(/^\uFEFF/,''));
const write=(file,data)=>fs.writeFileSync(path.join(out,file),typeof data==='string'?data:JSON.stringify(data,null,2));
fs.mkdirSync(out,{recursive:true});
const modules=path.join(out,'node_modules');
function link(name,target){
 const dest=path.join(modules,name);
 fs.mkdirSync(path.dirname(dest),{recursive:true});
 if(!fs.existsSync(dest))fs.symlinkSync(target,dest,process.platform==='win32'?'junction':'dir');
 assert.equal(fs.realpathSync(dest),fs.realpathSync(target));
}
link('@laurentium/eve-kit',eve);
for(const name of ['react','react-dom','@ui-sdk/core','@ui-sdk/react','zod','eve','esbuild','playwright'])
 link(name,path.join(eve,'node_modules',name));
for(const name of ['remotion','@remotion/player'])link(name,path.join(engines,name));
for(const file of fs.readdirSync(src).filter(f=>/\.tsx?$/.test(f)))fs.copyFileSync(path.join(src,file),path.join(out,file));
write('package.json',{type:'module',private:true});
const req=createRequire(path.join(out,'package.json'));
const local=file=>import(pathToFileURL(path.join(out,file)));
const {kit}=await local('kit.ts'),{default:tool}=await local('director_cue.ts');
const {Cue}=await local('contract.ts');
const skills=[];
for(const rel of json(path.join(repo,'skills.sh.json')).paths){
 const dir=fs.realpathSync(path.join(repo,rel));
 if(!dir.startsWith(fs.realpathSync(repo)+path.sep))throw Error('Skill directory outside checkout');
 for(const name of fs.readdirSync(dir).sort()){
  if(!/^[a-z0-9-]+$/.test(name))continue;
  const file=path.join(dir,name,'SKILL.md');
  if(!fs.existsSync(file)||!fs.realpathSync(file).startsWith(dir+path.sep))continue;
  const bytes=fs.readFileSync(file), desc=bytes.toString('utf8').match(/^description:\s*(.+)$/m)?.[1];
  if(desc)skills.push({name,summary:desc.slice(0,600),sha256:createHash('sha256').update(bytes).digest('hex')});
 }
}
// Bring installed Director packs and approved skills into the same selectable cue.
const {execFileSync}=await import('node:child_process');
const imported=JSON.parse(execFileSync(process.env.DIRECTOR_PYTHON||'python',['-B',path.resolve(src,'../catalog.py'),'index'],{encoding:'utf8'}));
for(const row of imported) if(!skills.some(x=>x.name===row.name)&&skills.length<80)skills.push(row);
const base={brief:'Move a live contour from the brief through the build and into review. Select a skill and scrub the sequence to inspect the handoff.',template:'coding-agent',design:'once',
 features:['AgentStatus','TaskTimeline','ToolResult','ArtifactCard']};
const incoming=process.argv[2]?Cue.parse(json(process.argv[2])):null;
const {component,...request}=incoming?.project||{...base,component:null};
if(component)request.component=component;
await kit.call('eve_search',{kind:'template',slug:request.template});
await kit.call('eve_get',{id:'template:'+request.template});
const plan=await kit.call('eve_plan',request);
const run=await kit.call('eve_run',request);
assert.ok(run.ok,JSON.stringify(run.checks));
const harness=plan.harness;
assert.equal((await kit.call('eve_from_harness',{project:harness})).template,request.template);
const cue=incoming||Cue.parse({version:1,project:plan.project,skills,selected:'reverse-any-video',framesPerFeature:60});
assert.deepEqual(cue.project,plan.project);
const skill=skills.find(s=>s.name===cue.selected);
assert.deepEqual(skill,cue.skills.find(s=>s.name===cue.selected),'Selected skill differs from local source');
const product=await kit.call('director_cue',{cue});
const {withTools,createHarness,loadCatalog}=await local('../eve/eve-kit/node.mjs');
const {request:schema,description}=await local('director_cue.ts');
const {z}=req('zod');
const host=withTools(createHarness({catalog:await loadCatalog()}),[{
 name:'x_director_cue',description,readOnly:true,inputSchema:z.toJSONSchema(schema),
 parse:args=>schema.parse(args),execute:args=>tool.execute(args)
}]);
const installed=await host.call('eve_import',{project:harness});
const exported=await host.call('eve_export',{id:installed.id});
assert.deepEqual(exported.project,harness);
assert.deepEqual(await host.call('x_director_cue',{cue}),product);
await assert.rejects(host.call('x_director_cue',{cue:{...cue,framesPerFeature:1}}));
const native=await tool.execute({cue});
assert.deepEqual(product,native);
await assert.rejects(kit.call('director_cue',{cue:{...cue,selected:'missing-skill'}}));
await assert.rejects(kit.call('director_cue',{cue:{...cue,framesPerFeature:0}}));
write('cue.json',cue);
write('project.json',harness);
fs.mkdirSync(path.join(out,'agent-project'),{recursive:true});
write('agent-project/project.json',product.project);
write('checks.json',run.checks);
write('entry.tsx',"import {registerRoot} from 'remotion';import {DirectorRoot} from './Sequence';import {Cue} from './contract';import cue from './cue.json';registerRoot(()=> <DirectorRoot cue={Cue.parse(cue)}/>);");
const js=req('esbuild').buildSync({entryPoints:[path.join(out,'Workbench.tsx')],bundle:true,minify:true,
 jsx:'automatic',nodePaths:[engines,path.join(eve,'node_modules')],preserveSymlinks:true,write:false,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
const font=fs.readFileSync(path.join(eve,'node_modules/@fontsource-variable/geist/files/geist-latin-wght-normal.woff2')).toString('base64');
write('index.html',fs.readFileSync(path.join(src,'shell.html'),'utf8')
 .replace('FONT64',()=>font).replace('CUE_JSON',()=>JSON.stringify(cue).replace(/</g,'\\u003c'))
 .replace('BUNDLE',()=>js.replace(/<\/script/gi,'<\\/script')));
const browser=await req('playwright').chromium.launch({channel:'msedge',headless:true});
try{
 const p=await browser.newPage({viewport:{width:1360,height:880},offline:true});
 const errors=[];p.on('pageerror',e=>errors.push(e.message));p.setDefaultTimeout(20000);
 await p.goto(pathToFileURL(path.join(out,'index.html')).href);
 await p.locator('[data-frame]').waitFor();await p.evaluate(()=>document.fonts.ready);
 await p.screenshot({path:path.join(out,'proof.png'),fullPage:true});
 const target=cue.selected==='motion'?'contrast':'motion';
 await p.getByRole('searchbox').fill(target);
 const toggle=p.getByRole('button',{name:target,exact:true});
 await toggle.focus();await p.keyboard.press('Space');
 assert.equal(await toggle.getAttribute('aria-pressed'),'true');
 const frame=()=>p.locator('[data-frame]').getAttribute('data-frame');
 const start=await frame();
 const play=p.locator('button[title^="Play"],button[aria-label^="Play"]').first();
 await play.click();await p.waitForFunction(f=>document.querySelector('[data-frame]').dataset.frame!==f,start);
 const [download]=await Promise.all([p.waitForEvent('download'),p.getByText('Save cue',{exact:true}).click()]);
 assert.equal(Cue.parse(json(await download.path())).selected,target);
 await p.setViewportSize({width:390,height:844});
 assert.equal(await p.evaluate(()=>document.documentElement.scrollWidth),390);
 assert.deepEqual(errors,[]);
 console.log(JSON.stringify({template:cue.project.template,skills:cue.skills.length,timing:product.timing,
  native:true,harness:true,kit:true,keyboard:true,playback:true,download:true,index:path.join(out,'index.html')}));
}finally{await browser.close()}
