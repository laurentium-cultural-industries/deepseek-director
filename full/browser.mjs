import {join,resolve} from 'node:path'
import {pathToFileURL} from 'node:url'
import {createRequire} from 'node:module'
import {readFile} from 'node:fs/promises'
import assert from 'node:assert/strict'
const base=resolve(import.meta.dirname,'../.creative/eve')
const req=createRequire(join(base,'tools/eve/package.json'))
const {chromium}=req('playwright')
const {unzipSync,strFromU8}=req('fflate')
export async function browserTest(url=pathToFileURL(join(base,'Director-Eve.html')).href){
 const browser=await chromium.launch({channel:'msedge',headless:true})
 try{
  const live=url.startsWith('http:')
  const p=await browser.newPage({viewport:{width:1440,height:960},acceptDownloads:true})
  p.setDefaultTimeout(35000)
  const errors=[]
  p.on('pageerror',e=>{console.log(e.message); errors.push(e.message)})
  p.on('console',m=>{if(m.type()==='error')console.log('browser error',m.text().slice(0,160))})
  p.on('dialog',d=>d.accept())
  await p.goto(url)
  const click=t=>p.getByRole('button',{name:t,exact:true}).click()
  await p.waitForSelector('#director')
  assert.equal(await p.locator('#style option').count(),311)
  assert.equal(await p.locator('#pick option').count(),22)
  await p.click('[data-slug=coding-agent]')
  await p.selectOption('#lang','fr')
  await p.fill('#title','Contour / 01')
  await p.fill('#brief','Un trait traverse le cadre.')
  await p.fill('#notes','Hold the final frame.')
  const draft=()=>p.evaluate(()=>window.eveHarness.readDraft())
  for(const system of ['udar','vs-style-swiss','udar']){
   await p.selectOption('#style',system)
   const data=await draft()
   assert.equal(data.style,system)
   assert.equal(data.notes,'Hold the final frame.')
   assert.equal(data.lang,'fr')
   assert.equal(data.title,'Contour / 01')
  }
  await p.evaluate(()=>scrollTo(0,0))
  await p.waitForTimeout(400)
  await p.screenshot({path:join(base,'screen.png')})
  await p.click('#gallery')
  await p.waitForSelector('dialog.gallery[open]')
  await p.keyboard.press('Escape')
  await p.click('#save')
  await p.waitForFunction(()=>!document.querySelector('.desk').inert)
  console.log('saved',await p.innerText('#status'))
  await p.click('#history')
  await p.waitForSelector('dialog[open]')
  await p.click('#close')
  const zip=async name=>{
   const [dl]=await Promise.all([p.waitForEvent('download'),click(name)])
   return unzipSync(await readFile(await dl.path()))
  }
  const files=await zip('Handoff ↓')
  assert.equal(JSON.parse(strFromU8(files['project.json'])).lang,'fr')
  assert.equal(JSON.parse(strFromU8(files['cue.json'])).project.template,'coding-agent')
  await click('Motion preview')
  await p.frameLocator('.director-player').locator('[data-frame][data-system=udar]').first().waitFor()
  await p.click('#close')
  if(live){
   const mixed=await zip('Mix ZIP ↓')
   const project=Object.keys(mixed).find(s=>s.endsWith('harness/project.json'))
   assert.equal(JSON.parse(strFromU8(mixed[project])).lang,'fr')
   await click('Prepare DeepSeek')
   await click('Prepare job')
   await p.getByText('Job prepared',{exact:true}).waitFor({timeout:160000})
   await p.click('#close')
  }
  await p.click('#build')
  await p.waitForSelector('dialog[open]')
  const built=await zip('Download build ↓')
  assert.ok(Object.keys(built).length>2)
  await p.click('#close')
  await p.setViewportSize({width:390,height:850})
  await p.evaluate(()=>scrollTo(0,0))
  await p.waitForTimeout(400)
  await p.screenshot({path:join(base,'phone.png')})
  assert.ok(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth))
  assert.deepEqual(errors,[])
  console.log('Edge passed',live?'desktop':'offline',Object.keys(built).length,'build files')
 }finally{await browser.close()}
}
if(process.argv[1]?.endsWith('browser.mjs'))await browserTest()
