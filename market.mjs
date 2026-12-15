// skills.sh SDK, isolated from all agents' global skill directories.
import {createRequire} from 'node:module';
import {fileURLToPath,pathToFileURL} from 'node:url';
import {dirname,join} from 'node:path';
import {mkdir,mkdtemp,rename,rm,readFile,writeFile,stat} from 'node:fs/promises';
const root=dirname(fileURLToPath(import.meta.url)),home=join(root,'.creative','registry');
const req=createRequire(join(home,'package.json'));
const [verb,subject,ref]=process.argv.slice(2);
async function main(){
  const S=await import(pathToFileURL(req.resolve('skills')).href);
  if(S.version!=='1.11.0')throw Error('Expected skills 1.11.0');
  if(verb==='find'&&subject?.trim()&&subject.length<=160){
    const results=await S.searchSkills(subject,{limit:8});
    return {version:S.version,skills:results.skills.slice(0,8).map(({name,source,url,installs})=>({name,source,url,installs}))};
  }
  if(verb!=='stage'||!/^[A-Za-z0-9][\w.-]*\/[A-Za-z0-9][\w.-]*@[a-z0-9][a-z0-9_.-]*$/.test(subject??'')||!/^[0-9a-f]{40}$/.test(ref??''))
    throw Error('Use find "query" or stage owner/repo@skill FULL_COMMIT');
  const [repo,name]=subject.split('@');
  const dir=join(home,'review');await mkdir(dir,{recursive:true});
  const work=await mkdtemp(join(dir,'.fetch-'));
  try{
    const src=await S.resolveSource(repo,{cwd:work,ref});
    try {
      if(src.commit!==ref)throw Error('Resolved commit differs from pin');
      const result=await S.installSkills(src,{cwd:work,skills:[name],agents:['universal'],mode:'copy',
        lockfile:false,telemetry:false,duplicates:'error',symlinks:'reject'});
      if(result.failed.length)throw Error('Staging failed for '+name);
      const base=join(work,'.agents','skills',name);
      if(!(await stat(join(base,'SKILL.md'))).isFile())throw Error('Missing SKILL.md');
      const key=repo.replace('/','--')+'--'+name+'--'+ref;
      await writeFile(join(work,'receipt.json'),JSON.stringify({repo,name,ref,key},null,2),{flag:'wx'});
      await rename(work,join(dir,key));
      return {review:key,read:join(dir,key,'.agents','skills',name,'SKILL.md'),activated:false};
    }finally{await src.dispose()}
  }finally{await rm(work,{recursive:true,force:true})}
}
try{console.log(JSON.stringify(await main()))}
catch(e){console.error(String(e.message).slice(0,260));process.exitCode=1}
