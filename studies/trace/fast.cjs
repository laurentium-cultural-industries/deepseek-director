const {chromium} = require('playwright')
const fs = require('node:fs'), {spawn,execFileSync} = require('node:child_process'), path=require('node:path')
const {once}=require('node:events'),{pathToFileURL}=require('node:url'),{createHash}=require('node:crypto')
const digest=x=>createHash('sha256').update(x).digest('hex')
async function render(){
 const source=path.join(__dirname,'Trace.html'), target=path.resolve(process.argv[2]||'Trace.mp4')
 if(!/\.mp4$/i.test(target)||fs.existsSync(target.replace(/\.mp4$/i,'.proof.json')))throw Error('Choose an MP4 path with no existing proof')
 if(fs.existsSync(target))throw Error('Choose a fresh output path')
 const browser=await chromium.launch({executablePath:process.env.CHROME,args:['--disable-gpu','--disable-dev-shm-usage']})
 const start=Date.now(), hashes={}
 try{
  const page=await browser.newPage({viewport:{width:1280,height:720},deviceScaleFactor:1})
  await page.goto(pathToFileURL(source).href+'?frame=0')
  await page.waitForFunction(()=>window.trace)
  const c=await page.context().newCDPSession(page)
  const video=spawn('ffmpeg',['-loglevel','error','-n','-f','image2pipe','-r','30','-vcodec','mjpeg','-i','-','-an','-c:v','libx264','-crf','15','-preset','veryfast','-pix_fmt','yuv420p','-movflags','+faststart',target],{stdio:['pipe','ignore','inherit']})
  const done=once(video,'exit')
  for(let f=0;f<150;f++){
   await page.evaluate(i=>trace.seek(i),f)
   const {data}=await c.send('Page.captureScreenshot',{format:'jpeg',quality:95})
   if(!video.stdin.write(Buffer.from(data,'base64')))await once(video.stdin,'drain')
   if(f%10===0) console.log(f,((Date.now()-start)/1000).toFixed(1))
  }
  video.stdin.end()
  if((await done)[0])throw Error('encoding failed')
  for(let f=89;f<=96;f++){
   const state=await page.evaluate(i=>trace.seek(i),f)
   if(state.hold&&(state.x!==state.baseline[0]||state.y!==state.baseline[1]))throw Error('anchor displacement')
   const png=await page.screenshot({type:'png'})
   hashes[f]=digest(png)
  }
  if(new Set([90,91,92,93,94,95].map(k=>hashes[k])).size!==1||hashes[89]===hashes[90]||hashes[95]===hashes[96])throw Error('wrong hold')
  const stream=JSON.parse(execFileSync('ffprobe',['-v','error','-count_frames','-show_entries','stream=codec_name,avg_frame_rate,duration,width,height,nb_read_frames','-of','json',target])).streams[0]
  if(stream.nb_read_frames!=='150'||stream.avg_frame_rate!=='30/1')throw Error('incorrect frame count or rate')
  fs.writeFileSync(target.replace(/\.mp4$/i,'.proof.json'),JSON.stringify({stream,browser:browser.version(),input:'CDP JPEG 95. PNG snapshots sampled independently from the same timeline.',png_sha256:hashes,source_sha256:digest(fs.readFileSync(source)),film_sha256:digest(fs.readFileSync(target))},null,2))
 }finally{await browser.close()}
}
render().catch(e=>{console.error(e);process.exit(1)})
