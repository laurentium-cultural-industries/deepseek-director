import {serve} from './server.mjs'
import {mkdtemp,rm} from 'node:fs/promises'
import {tmpdir} from 'node:os'
import {join} from 'node:path'
import assert from 'node:assert/strict'
async function mcp(base){
 let id=0
 const headers={'Content-Type':'application/json','Accept':'application/json, text/event-stream'}
 async function call(method,params){
  const response=await fetch(base+'/eve/v1/mcp',{method:'POST',headers,body:JSON.stringify({jsonrpc:'2.0',...(method.startsWith('notifications/')?{}:{id:++id}),method,params})})
  assert.ok(response.ok,'MCP '+method+' failed with '+response.status)
  if(response.headers.has('mcp-session-id'))headers['Mcp-Session-Id']=response.headers.get('mcp-session-id')
  const body=await response.text()
  if(!body)return
  const packet=JSON.parse(body.startsWith('{')?body:body.split(/\r?\n/).find(x=>x.startsWith('data:')).slice(5))
  assert.ok(!packet.error,'MCP error '+packet.error?.message)
  return packet.result
 }
 const version=await call('initialize',{protocolVersion:'2025-06-18',capabilities:{},clientInfo:{name:'director',version:'3'}})
 headers['MCP-Protocol-Version']=version.protocolVersion
 await call('notifications/initialized',{})
 const {tools}=await call('tools/list',{})
 console.log('MCP tools',tools.map(t=>t.name))
 const tool=tools.find(t=>t.name.endsWith('schedule_cut'))
 assert.ok(tool)
 const result=await call('tools/call',{name:tool.name,arguments:{fps:30,steps:[{label:'Hold',frames:12},{label:'Release',frames:18}]}})
 assert.ok(!result.isError)
 assert.match(JSON.stringify(result),/Release/)
 console.log('MCP schedule passed')
}
export async function integration(baseUrl){
 await mcp(baseUrl)
 const state=await mkdtemp(join(tmpdir(),'director-session-'))
 let s=await serve({state,baseUrl})
 try{
  const post=async(route,body,expected=200,authorized=true)=>{
   const {origin,hash}=new URL(s.url)
   const r=await fetch(origin+'/'+route,{method:'POST',headers:{origin,'content-type':'application/json',authorization:authorized?'Bearer '+hash.split('=')[1]:'Bearer invalid'},body:JSON.stringify(body)})
   assert.equal(r.status,expected,route+' received '+r.status)
   return r.json()
  }
  const tools='api/v1/tools/eve_'
  await post(tools+'list',{},403,false)
  const p=await post(tools+'create',{title:'Kinetic',template:'coding-agent',brief:'Review one transition',lang:'fr',style:'udar',notes:'private-note'})
  const id=p.id,ref={id,revision:p.revision}
  const preview=await post('director/preview',ref)
  assert.ok(!preview.message.includes('private-note'))
  await post('director/run',{...ref,digest:'bad'},409)
  const reply=await post('director/run',{...ref,digest:preview.digest})
  assert.equal(reply.reply,'Workshop local model completed.')
  await post('director/run',{...ref,digest:preview.digest},409)
  await s.close()
  s=await serve({state,baseUrl})
  assert.equal((await post('director/status',ref)).revision,p.revision)
  assert.ok((await post('director/snapshot',ref)).events.some(e=>e.text===reply.reply))
  assert.ok((await post('director/observe',ref)).length>0)
  const next=await post(tools+'update',{...ref,style:'vs-style-swiss'})
  ref.revision=next.revision
  const again=await post('director/preview',ref)
  assert.equal(again.mode,'send')
  assert.equal((await post('director/run',{...ref,digest:again.digest})).status,'completed')
  await post('director/end',ref)
  console.log('Director passed authorization, revision binding, replay refusal, restart, continuation and end')
 }finally{await s.close();await rm(state,{recursive:true,force:true})}
}
