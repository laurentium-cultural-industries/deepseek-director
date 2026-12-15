import {spawn} from 'node:child_process'
import {startAgent} from './agent-host.mjs'
import {serve} from './server.mjs'
const agent=await startAgent()
try{
 const host=await serve({baseUrl:agent.baseUrl})
 spawn('rundll32.exe',['url.dll,FileProtocolHandler',host.url],{stdio:'ignore'}).unref()
 console.log('Director and Eve are ready. Close with Ctrl+C.')
 await Promise.race([agent.exited,new Promise(resolve=>process.once('SIGINT',resolve))])
 await host.close()
}finally{await agent.close()}
