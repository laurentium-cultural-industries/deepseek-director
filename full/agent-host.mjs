import {spawn,spawnSync} from 'node:child_process'
import {cp,readFile,writeFile,mkdtemp,rm,symlink} from 'node:fs/promises'
import {join,resolve} from 'node:path'
import {once} from 'node:events'
import {tmpdir} from 'node:os'
import {fileURLToPath} from 'node:url'
const base=resolve(import.meta.dirname,'../.creative/eve'),live=join(base,'runtime')
export async function startAgent({fixture=false,port=49183}={}){
 if(!fixture&&!process.env.DEEPSEEK_API_KEY)throw Error('Set DEEPSEEK_API_KEY in this terminal to start the local Eve agent.')
 const cwd=fixture?await mkdtemp(join(tmpdir(),'director-eve-')):live
 const env={...process.env}
 if(fixture){
  for(const k of Object.keys(env))if(/(token|_key|password|^EVE_|^VERCEL_)/i.test(k))delete env[k]
  for(const p of ['agent','tsconfig.json','package.json'])await cp(join(live,p),join(cwd,p),{recursive:true})
  const fixtureSource=await readFile(join(base,'tools/eve/starter/test/local-agent.ts'),'utf8')
  if(!fixtureSource.includes('"read_project"'))throw Error('Review fixture source')
  await writeFile(join(cwd,'agent/agent.ts'),fixtureSource.replace('"read_project"','"template"'))
  await symlink(join(live,'node_modules'),join(cwd,'node_modules'),'junction')
 }
 const baseUrl='http://127.0.0.1:'+port
 const child=spawn(process.execPath,[join(live,'node_modules/eve/bin/eve.js'),'dev','--host','127.0.0.1','--port',String(port),'--no-ui','--no-default-extensions'],{cwd,env,stdio:['ignore','pipe','pipe']})
 const exited=once(child,'exit')
 async function close(){
  if(child.exitCode===null && child.signalCode===null){
   if(process.platform==='win32')spawnSync('taskkill',['/pid',String(child.pid),'/t','/f'],{stdio:'ignore'})
   else child.kill()
   await exited
  }
  if(fixture)await rm(cwd,{recursive:true,force:true,maxRetries:5})
 }
 let log='',timer
 try{
  await new Promise((ok,fail)=>{
   timer=setTimeout(()=>fail(Error('Eve took too long to start')),600000)
   child.once('error',fail)
   child.once('exit',()=>fail(Error('Eve exited before it was ready')))
   for(const s of [child.stdout,child.stderr])s.on('data',b=>{
    if(!fixture||process.env.DIRECTOR_TEST)process.stderr.write(b)
    log=(log+b).slice(-4000).replace(/\x1b\[[0-9;]*m/g,'')
    if(log.includes('[DEV] ready at '+baseUrl))ok()
   })
  })
  return {baseUrl,close,exited}
 }catch(e){if(fixture)console.error(log);await close();throw e}finally{clearTimeout(timer)}
}
if(process.argv[1]&&resolve(process.argv[1])===fileURLToPath(import.meta.url)){
 const agent=await startAgent()
 process.once('SIGINT',agent.close)
 await agent.exited
}
