import {readFile,writeFile,cp,mkdir,copyFile} from 'node:fs/promises'
import {join,resolve} from 'node:path'
import {spawnSync} from 'node:child_process'
import {pathToFileURL} from 'node:url'
import assert from 'node:assert/strict'
const src=import.meta.dirname,base=resolve(src,'../.creative/eve'),host=join(base,'runtime'),sdk=join(base,'eve-kit'),kit=join(base,'tools/eve')
await mkdir(host,{recursive:true})
const data=async p=>JSON.parse(await readFile(p,'utf8'))
const expected=await data(join(src,'package.json'))
await copyFile(join(src,'package.json'),join(host,'package.json'))
if(process.argv.includes('--install')){
 const install=spawnSync(process.platform==='win32'?'npm.cmd':'npm',['install','--ignore-scripts','--no-audit','--no-fund','--prefer-offline'],{cwd:host,shell:process.platform==='win32',stdio:'inherit'})
 assert.equal(install.status,0,'Eve runtime dependencies failed to install')
}
for(const [name,version] of Object.entries(expected.dependencies))assert.equal((await data(join(host,'node_modules',name,'package.json'))).version,version,name)
const catalog=await data(join(sdk,'web/catalog.json'))
const mix=await import(pathToFileURL(join(kit,'dist/index.js')))
assert.equal(catalog.revision,mix.harnessRevision,'Refresh the isolated Mix catalogue first')
await cp(join(sdk,'native'),join(host,'native'),{recursive:true})
await cp(join(src,'agent'),join(host,'agent'),{recursive:true})
for(const p of ['channels/eve.ts','sandbox.ts'])await copyFile(join(kit,'starter/agent',p),join(host,'agent',p))
const lib=join(host,'agent/lib')
await mkdir(lib,{recursive:true})
for(const p of ['director_cue.ts','contract.ts']) await copyFile(join(src,'../ui',p),join(lib,p))
await writeFile(join(host,'agent/tools/director_cue.ts'),"export {default} from '../lib/director_cue.ts'\n")
const index={templates:catalog.templates.map(({id,title,steps,integrations})=>({id,title,steps,integrations})),
 styles:catalog.styles.map(({id,title,tokens})=>({id,title,tokens})),parts:catalog.parts.map(({id,title,district})=>({id,title,district}))}
for(const k of Object.keys(index))await writeFile(join(lib,k+'.json'),JSON.stringify(index[k]))
await writeFile(join(lib,'index.ts'),Object.keys(index).map(k=>"import "+k+" from './"+k+".json' with {type:'json'}\nexport {"+k+"}").join('\n'))
const skills=join(host,'agent/skills')
await mkdir(skills,{recursive:true})
for(const name of ['director-studio','eve-composition','film-reverse'])await copyFile(join(src,'../plugin/skills',name,'SKILL.md'),join(skills,name+'.md'))
await copyFile(join(kit,'starter/tsconfig.json'),join(host,'tsconfig.json'))
console.log('Prepared',expected.dependencies, Object.fromEntries(Object.entries(index).map(([k,v])=>[k,v.length])))
