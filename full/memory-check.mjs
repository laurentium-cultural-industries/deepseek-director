// Run against the installed editor. A disposable lesson and project stay in temporary state.
import {serve} from './server.mjs'
import {mkdtemp,rm,mkdir,writeFile,readFile} from 'node:fs/promises'
import {tmpdir} from 'node:os'
import {join} from 'node:path'
import {createHash} from 'node:crypto'
import assert from 'node:assert/strict'

const state=await mkdtemp(join(tmpdir(),'director-memory-'))
const hash=text=>createHash('sha256').update(text).digest('hex')
let host
try{
 const id='lesson-0123456789abcdefabcd'
 const path=join(state,'.learning',id)
 const rule='Hold the rotating aperture for six frames.'
 const counterexample='Let the aperture move during a continuous pan.'
 const manifest=JSON.stringify({id,lane:'motion',source:'private-fixture',rule,counterexample,keywords:'rotating aperture'})
 const skill='# Synthetic aperture fixture'
 const review=JSON.stringify({decision:'accept',opened:true})
 await mkdir(join(state,'fixture','reviews'),{recursive:true})
 await writeFile(join(state,'fixture','reviews','1.json'),review)
 await mkdir(path,{recursive:true})
 await writeFile(join(path,'manifest.json'),manifest)
 await writeFile(join(path,'SKILL.md'),skill)
 await writeFile(join(path,'change-00000001.json'),JSON.stringify({
  at:new Date().toISOString(),decision:'approve',exception_checked:true,holdout:'fixture',
  manifest:hash(manifest),skill:hash(skill),evidence:hash(review)
 }))
 host=await serve({state,baseUrl:null})
 const {origin,hash:fragment}=new URL(host.url)
 assert.equal(new URL(origin).hostname,'127.0.0.1')
 async function post(route,data,status=200){
  const r=await fetch(origin+'/'+route,{method:'POST',redirect:'error',
   headers:{origin,'content-type':'application/json',authorization:'Bearer '+fragment.split('=')[1]},
   body:JSON.stringify(data)})
  assert.equal(r.status,status,route+' received '+r.status)
  return r.json()
 }
 const p=await post('api/v1/tools/eve_create',{title:'Iris',template:'coding-agent',
  brief:'Review the rotating aperture',lang:'en',style:'udar'})
 const ref={id:p.id,revision:p.revision,lane:'motion',url:null,skill:'eve-composition'}
 const prepare=(opts={},status)=>post('director/prepare',{...ref,...opts},status)
 const first=await prepare()
 const brief=await readFile(first.brief,'utf8')
 const data=JSON.parse(await readFile(join(state,first.job,'job.json'),'utf8'))
 assert.deepEqual(first.memory,{mode:'auto',bytes:data.memory.bytes,lessons:[{rule,counterexample}]})
 assert.ok(first.memory.bytes>0&&first.memory.bytes<=1024)
 assert.ok(brief.includes(rule)&&brief.includes(counterexample))
 assert.equal(hash(brief),data.brief_hash)
 const off=await prepare({memory:'off'})
 assert.notEqual(first.job,off.job)
 assert.deepEqual(off.memory,{mode:'off',bytes:0,lessons:[]})
 assert.ok(!(await readFile(off.brief,'utf8')).includes(rule))
 await writeFile(join(path,'change-00000002.json'),JSON.stringify({decision:'rollback'}))
 assert.deepEqual(await prepare({memory:'auto'}),first)
 assert.equal(await readFile(first.brief,'utf8'),brief)
 await prepare({memory:'unsupported'},400)
 const next=await post('api/v1/tools/eve_update',{id:p.id,revision:p.revision,style:'vs-style-swiss'})
 const fresh=await prepare({revision:next.revision})
 assert.deepEqual(fresh.memory,{mode:'auto',bytes:0,lessons:[]})
 console.log('Eve memory passed. Recalled 1 lesson,',first.memory.bytes,'bytes. Opt-out, frozen re-open and rollback passed.')
}finally{
 try{await host?.close()}finally{await rm(state,{recursive:true,force:true})}
}
