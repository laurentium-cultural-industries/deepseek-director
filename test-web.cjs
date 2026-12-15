#!/usr/bin/env node
'use strict';
// Local-only fixtures. All temporary paths stay below this directory.
const assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path');
const sha=text=>require('node:crypto').createHash('sha256').update(text).digest('hex');
const {promisify}=require('node:util'),run=promisify(require('node:child_process').execFile);
const server=require('node:http').createServer((req,res)=>{
  const login=req.url==='/login';
  res.writeHead(login?401:200,{'Content-Type':'text/html'});
  res.end(login?'<title>Sign in</title><main>Sign in required</main>':
    '<meta name="viewport" content="width=device-width, initial-scale=1"><title>Test</title>'+
    '<style>body{background:white;color:black}button{color:black;background:white;width:150px;height:50px;font-size:16px}button:hover{background:yellow}</style>'+
    '<main><button id="control">Inspect</button></main>');
});
server.listen(0,'127.0.0.1',async()=>{
  const tmp=fs.mkdtempSync(path.join(__dirname,'fixture-'));
  try{
    async function check(name,extra=[]){
      const out=path.join(tmp,name);
      const route='http://127.0.0.1:'+server.address().port+'/'+name;
      const url=name==='valid'?route+'?view=private-query#private-fragment':route;
      const code=await run(process.execPath,[path.join(__dirname,'web.cjs'),url,'--out',out,...extra],{timeout:90000}).then(()=>0,e=>e.code);
      const report=JSON.parse(fs.readFileSync(path.join(out,'web.json')));
      assert.equal(report.url,route);
      assert.equal(code,name==='valid'?0:1,JSON.stringify(report.failures));
      assert.equal(report.ok,code===0);
      if(name==='valid'){
        assert(!JSON.stringify(report).includes('private-'));
        assert.equal(report.routeSha256,sha(url));
        assert(report.checks.every(row=>row.landed===route && row.routeSha256===sha(url)));
        await run(process.env.PYTHON||'python',['-B','-c',`
import sys
from pathlib import Path
from receipts import inspect_web, read
path, url = Path(sys.argv[1]), sys.argv[2]
report = read(path)
inspect_web(report, path, url)
for wrong in (url.split('#')[0], url.replace('view=', 'other=')):
    try:
        inspect_web(report, path, wrong)
    except ValueError:
        continue
    raise AssertionError("Mismatched route passed")
`,path.join(out,'web.json'),url],{cwd:__dirname});
      }
      return report;
    }
    const auth=await check('login');
    assert(auth.checks[0].auth && auth.failures.length>0);
    const broken=await check('missing',['--playwright',path.join(tmp,'missing-package')]);
    assert(broken.failures.length>0 && !broken.captures.length);
    const valid=await check('valid',['--selector','#control']);
    assert.equal(valid.checks.length,12);
    assert.equal(valid.captures.filter(c=>c.state==='hover').length,6);
    assert.equal(valid.captures.filter(c=>c.state==='focus').length,12);
    assert.equal(valid.captures.filter(c=>c.state==='reduced').length,4);
    assert.equal(valid.captures.filter(c=>c.state==='initial').length,12);
    console.log('PASS login barrier, unavailable Playwright, private query and fragment, complete local matrix with focus, hover and reduced motion');
  }catch(e){console.error(e);process.exitCode=1;}
  finally{server.close();fs.rmSync(tmp,{recursive:true,force:true});}
});
