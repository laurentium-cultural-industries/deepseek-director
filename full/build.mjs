// Compose the owner's actual Harness sources. Stop if an upstream hook changes.
import {readFileSync,writeFileSync,readdirSync} from 'node:fs'
import {join,resolve} from 'node:path'
import {pathToFileURL} from 'node:url'
import {createRequire} from 'node:module'
import assert from 'node:assert/strict'
const dir=import.meta.dirname,base=resolve(dir,'../.creative/eve'),web=join(base,'eve-kit/web'),kit=join(base,'tools/eve')
const read=p=>readFileSync(p,'utf8'),asset=p=>read(join(web,p)),req=createRequire(join(kit,'package.json'))
const esbuild=req('esbuild')
const catalog=JSON.parse(asset('catalog.json'))
const {createKit,harnessRevision}=await import(pathToFileURL(join(kit,'dist/index.js')))
assert.equal(harnessRevision,catalog.revision)
const mix=createKit(), plans={}
for(const t of catalog.templates){
 const {project}=await mix.call('eve_plan',{template:t.id,brief:'Director sequence'})
 assert.equal(project.template,t.id)
 plans[t.id]=project
}
const ui=read(join(base,'../ui/index.html'))
const cue=JSON.parse(read(join(base,'../ui/cue.json')))
const panel=read(join(dir,'art.mjs')).replace('export function','function')+'\n'+read(join(dir,'panel.mjs'))
function patch(source,needle,value){
 assert.ok(source.includes(needle),'Missing Harness hook '+needle)
 return source.replace(needle,()=>value)
}
let app=patch(asset('app.mjs'),"import { archive } from './download.mjs';",
 "import {zipSync,strToU8} from 'fflate'; const archive=(catalog,bundle)=>pack(bundle.files);")
let start=app.indexOf("const response = await fetch('./catalog.json');"),end=app.indexOf('local = h = createHarness(',start)
assert.ok(start>0 && end>start)
app=app.slice(0,start)+'catalog = '+JSON.stringify(catalog)+'; hosted=false;\n  '+app.slice(end)
app=patch(app,"if (url.href !== location.href)","if (location.protocol!=='file:' && url.href !== location.href)")
app=patch(app,'local = h = createHarness({ catalog, store: browserStore() });',
 'local = h = createHarness({ catalog, store: browserStore() }); if(key) h=desktop=createClient({baseUrl:location.origin,token:key});')
app=patch(app,'installGallery({ catalog, apply, lang });','installGallery({ catalog, apply, lang }); installDirector();')
app=patch(app,"if (!hosted) box.append(code('node cli.mjs build project.json my-app'));",
 "if (!hosted) box.append(row(button('Download build ↓',()=>download('eve-build.zip',pack(files)),'primary'),button('Director handoff ↓',handoff)));")
app=patch(app,'const query =', 'const plans='+JSON.stringify(plans)+',seed='+JSON.stringify(cue)+',player='+JSON.stringify(ui)+';\n'+panel+'\nconst query =')
const bundle=(contents,loader)=>esbuild.buildSync({stdin:{contents,loader,resolveDir:web},bundle:true,platform:'browser',format:'iife',
 nodePaths:[join(kit,'node_modules')],loader:{'.woff2':'dataurl','.woff':'dataurl','.svg':'dataurl'},minify:true,write:false}).outputFiles[0].text
const js=bundle(app,'js').replace(/<\/script/gi,'<\\/script')
const css=bundle('@import "./eve.css"; @import "./i18n.css";\n'+read(join(dir,'director.css')),'css')
let html=asset('index.html').replace(/<link rel="stylesheet"[^>]*>/g,'').replace(/<title>.*?<\/title>/,'<title>Director / Eve Harness</title>')
html=patch(html,'</head>','<style>'+css+'</style></head>')
const notices=readdirSync(web,{recursive:true}).filter(p=>/OFL\.txt$/i.test(p)).map(p=>asset(p))
assert.ok(notices.length>=8,'Missing font licences')
html=patch(html,'</body>','<template id="font-licences">'+notices.join('\n').replaceAll('&','&amp;').replaceAll('<','&lt;')+'</template></body>')
html=patch(html,'<script type="module" src="./app.mjs"></script>','<script>'+js+'</script>')
writeFileSync(join(base,'Director-Eve.html'),html)
console.log('Director / Eve',Buffer.byteLength(html),catalog.styles.length,catalog.templates.length,catalog.parts.length,cue.skills.length)
