// Publish just the portable page and a short handoff guide. The rest of this repository stays private.
const fs = require('node:fs')
const path = require('node:path')
const {createHash} = require('node:crypto')
const assert = require('node:assert/strict')
const source = fs.readFileSync(path.join(__dirname,'Loom.html'),'utf8')
assert.match(source, /<script id="director-assignment" type="application\/json">null<\/script>/)
for (const id of ['director-assignment', 'director-review', 'director-stills']) {
  const slots = [...source.matchAll(new RegExp('<script id="'+id+'" type="application/json">([\\s\\S]*?)</script>', 'g'))]
  assert.equal(slots.length, 1, 'Expected one '+id+' slot')
  assert.equal(slots[0][1].trim(), 'null', 'Remove saved data from '+id+' before publishing')
}
assert.match(source, /window\.Director=/)
assert(!/https?:\/\/github\.com\/laurentium-cultural-industries|<script[^>]* src=|<iframe |DIRECTOR_STATE|D:\\LCI-Render/i.test(source))
const dir = path.join(__dirname,'dist')
fs.mkdirSync(dir,{recursive:true})
const files = {'index.html':source,'Director.html':source,'agent.md':fs.readFileSync(path.join(__dirname,'agent.md'),'utf8')}
const hashes = {}
for (const [name,content] of Object.entries(files)){
  fs.writeFileSync(path.join(dir,name),content)
  hashes[name] = createHash('sha256').update(content).digest('hex')
}
fs.writeFileSync(path.join(dir,'version.json'),JSON.stringify({schema:'director.public/1',files:hashes})+'\n')
assert.deepEqual(fs.readdirSync(dir).sort(),['Director.html','agent.md','index.html','version.json'])
console.log('Director HTML',hashes['Director.html'])
