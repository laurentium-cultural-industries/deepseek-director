// Existing Laurentium Eve Harness SDK + Eve Mix. All planning is local.
import {readFile,writeFile,mkdir,access} from 'node:fs/promises';
import {fileURLToPath,pathToFileURL} from 'node:url';
import {dirname,join,resolve} from 'node:path';
import {isDeepStrictEqual} from 'node:util';
import {createHash} from 'node:crypto';
const home=dirname(fileURLToPath(import.meta.url));
const sdk=join(home,'.creative/eve/eve-kit'),mix=join(home,'.creative/eve/tools/eve');
const root=resolve(process.env.DIRECTOR_STATE||join(home,'.state'));
const load=async name=>JSON.parse(await readFile(name,'utf8'));
const moduleAt=p=>import(pathToFileURL(p).href);
const write=(path,value)=>writeFile(path,JSON.stringify(value,null,2)+'\n',{flag:'wx'});
const [verb,subject='',arg='',...parts]=process.argv.slice(2);
const emit=x=>console.log(JSON.stringify(x,null,2));
const check=(condition,text)=>{if(!condition)throw Error(text)};
const active=async file=>{try{await access(file);return true}catch{return false}};
const briefRow=({id,title,description})=>({id,title,description:description?.slice(0,120)});
async function main(){
  if(verb==='mix-mcp'){
    // The standalone Mix process must never inherit live account / messaging credentials.
    for(const key of Object.keys(process.env))if(key.startsWith('EVE_'))delete process.env[key];
    process.argv=[process.execPath,join(mix,'dist/cli.js'),'mcp'];
    await moduleAt(process.argv[1]);return;
  }
  const catalog=await load(join(sdk,'web/catalog.json'));
  const {createHarness,memoryStore}=await moduleAt(join(sdk,'web/sdk.mjs'));
  const harness=createHarness({catalog,store:memoryStore()});
  const hasMix=await active(join(mix,'dist/index.js'));
  if(verb==='doctor')return emit({revision:catalog.revision,mix:hasMix,...(await harness.call('eve_catalog',{}))});
  if(verb==='templates')return emit(catalog.templates.map(briefRow));
  if(verb==='parts'||verb==='styles'){
    const tokens=subject.toLowerCase().match(/[\p{L}\p{N}]+/gu)??[];
    return emit(catalog[verb].filter(x=>tokens.every(t=>(x.id+' '+x.title+' '+x.description).toLowerCase().includes(t))).slice(0,12).map(briefRow));
  }
  if(verb==='exchange'){
    check(hasMix,'Eve Mix needs its build first');
    const kit=(await moduleAt(join(mix,'dist/index.js'))).createKit();
    const r=await kit.call('eve_search',{q:subject,kind:'component',status:'ready'});
    return emit(r.items.slice(0,8).map(({id,title,summary,slug})=>({id,title,summary,slug})));
  }
  if(verb==='roundtrip'){
    check(hasMix,'Build Mix first');
    const {spawnSync}=await import('node:child_process');
    for(const script of ['harness','roundtrip']){
      const r=spawnSync(process.execPath,['scripts/'+script+'.mjs',sdk],{cwd:mix,stdio:'inherit'});
      check(r.status===0,'Eve '+script+' failed');
    }return;
  }
  check(['assemble','import'].includes(verb)&&/^[A-Za-z0-9][A-Za-z0-9._-]{0,79}$/.test(subject),'Use doctor, templates, styles QUERY, parts QUERY, exchange QUERY, roundtrip, assemble JOB [STYLE PART...] or import JOB PROJECT_FILE');
  const folder=join(root,subject),out=join(folder,'eve');
  const job=await load(join(folder,'job.json'));
  check(job.id===subject&&job.studio,'Use a creative Director job');
  const style=arg||'instrument';
  let project,bundle;
  if(verb==='import'){
    const src=await load(arg);
    const created=await harness.call('eve_import',{project:src});
    ({project}=await harness.call('eve_export',{id:created.id}));
    check(isDeepStrictEqual(src,project),'Portable project changed on import');
    bundle=await harness.call('eve_run',{id:created.id,revision:created.revision});
  }else{
    const template=job.eve||job.studio.eve_default;
    const primary=catalog.templates.find(x=>x.id===template);
    check(primary,'Use a real Eve template ID from templates');
    const donors=['memory-agent',template,'software-factory'];
    const steps=[catalog.templates.find(x=>x.id===donors[0]).steps[1],...primary.steps,
      'Inspect the actual viewport or cut and report the weakest moment',
      catalog.templates.find(x=>x.id===donors[2]).steps.at(-1),'Record one accepted repair and its exception'];
    const created=await harness.call('eve_create',{title:'Director / '+subject,brief:job.task,template,
      steps:[...new Set(steps)],style,parts,notes:'Director workflow '+job.studio.workflow+' / '+job.studio.roles.join(', ')});
    ({project}=await harness.call('eve_export',{id:created.id}));
    bundle=await harness.call('eve_run',{id:created.id,revision:created.revision});
  }
  check(bundle.execution==='local','Expected local execution');
  let zip,checks;
  if(hasMix){
    const {createKit,zipProject}=await moduleAt(join(mix,'dist/index.js'));
    // Mix 6ac7300 predates the editor's lang field. Keep the full portable file
    // beside the strict, runnable Mix input for a lossless return to the editor.
    const {lang,...compatible}=project;
    const kit=createKit(),input=await kit.call('eve_from_harness',{project:compatible});
    const result=await kit.call('eve_run',input);
    check(result.ok,'Mix acceptance checks failed');
    const built=await kit.call('eve_scaffold',input);
    check(isDeepStrictEqual(compatible,JSON.parse(built.files['project.json'])),'Project drifted on exchange');
    if(lang)built.files['harness/project.json']=JSON.stringify(project,null,2)+'\n';
    for(const [name,body] of Object.entries(bundle.files))built.files['harness/'+name]=body;
    zip=zipProject(built.files);
    checks={ok:result.ok,files:Object.keys(built.files).length,sha256:createHash('sha256').update(zip).digest('hex')};
  }
  const target=join(out,'source');
  await mkdir(out);
  const {scaffold}=await moduleAt(join(sdk,'scaffold.mjs'));
  await scaffold({dir:target,bundle,catalog,includeTemplate:true});
  await write(join(out,'project.json'),project);
  if(zip)await writeFile(join(out,'mix.zip'),zip,{flag:'wx'});
  const receipt={job:subject,template:project.template,style:project.style,parts:project.parts,workflow:job.studio.workflow,
     skills:job.studio.documents,roles:job.studio.roles,revision:project.catalog,local:true,mix:checks??null};
  await write(join(out,'assembly.json'),receipt);
  emit({...receipt,out});
}
main().catch(e=>{console.error(e.message);process.exitCode=1});
