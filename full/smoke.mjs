import {startAgent} from './agent-host.mjs'
import {join,resolve} from 'node:path'
import {pathToFileURL} from 'node:url'
import assert from 'node:assert/strict'
import {createServer} from 'node:net'
import {once} from 'node:events'
const dir=resolve(import.meta.dirname,'../.creative/eve/runtime')
const {createEveBridge}=await import(pathToFileURL(join(dir,'native/index.mjs')))
const free=createServer().listen(0,'127.0.0.1')
await once(free,'listening')
const port=free.address().port
await new Promise(r=>free.close(r))
const agent=await startAgent({fixture:true,port})
try{
 const bridge=createEveBridge({baseUrl:agent.baseUrl,subject:'local-test',authorize:()=>true})
 assert.equal((await bridge.health()).status,'ready')
 const {key,delivery}=await bridge.open('List local workflow templates.')
 const receipt=await delivery.result()
 console.log('Open',receipt.status,receipt.reply)
 assert.equal(receipt.reply,'Workshop local model completed.')
 const snapshot=await bridge.snapshot(key)
 console.log('Events',snapshot.map(e=>e.type))
 const call=snapshot.find(e=>e.type==='call.settled')
 assert.equal(call.data.outcome,'completed')
 assert.equal(call.data.output.length,22)
 const replay=[]
 for await(const event of bridge.observe(key))replay.push(event)
 assert.ok(replay.length>0)
 console.log('Resume', (await bridge.resume(key)).streamIndex)
 const next=await bridge.send(key,'Check a second turn.')
 assert.equal((await next.result()).status,'completed')
 await bridge.end(key,'Local fixture complete')
 console.log('Eve real HTTP SDK and fixture model passed')
 if(process.argv.includes('--all')){
  const {integration}=await import('./integration.mjs')
  await integration(agent.baseUrl)
 }
}finally{await agent.close()}
