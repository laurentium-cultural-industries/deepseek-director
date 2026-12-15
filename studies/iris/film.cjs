// Capture the real interactive UI in Chromium. CHROME may point to Edge.
const { chromium }=require('playwright'), { pathToFileURL }=require('node:url')
const path=require('node:path'), fs=require('node:fs'), { once }=require('node:events')
const { spawn,execFileSync }=require('node:child_process'),{createHash}=require('node:crypto')
const hash=file=>createHash('sha256').update(fs.readFileSync(file)).digest('hex')
const target=path.resolve(process.argv[2]||'Iris.mp4'),source=path.resolve(__dirname,'Iris.html')
const receipt=target.replace(/\.mp4$/i,'.json')
async function main(){
 if(!/\.mp4$/i.test(target)||fs.existsSync(target)||fs.existsSync(receipt))throw Error('Supply a fresh MP4 path')
 const b=await chromium.launch({executablePath:process.env.CHROME,timeout:120000,args:process.env.IRIS_SOFTWARE?['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--disable-dev-shm-usage']:[]})
 let encoder
 try {
  const page=await b.newPage({viewport:{width:1280,height:800},deviceScaleFactor:1,reducedMotion:'reduce'})
  page.setDefaultTimeout(120000)
  const errors=[]
  page.on('pageerror',e=>errors.push(String(e)))
  await page.goto(pathToFileURL(source).href+'?frame=0')
  await page.waitForFunction(()=>!!window.player)
  const client=await page.context().newCDPSession(page)
  const backend=await page.locator('#iris').getAttribute('data-renderer')
  const started=Date.now()
  encoder=spawn('ffmpeg',['-loglevel','error','-n','-f','image2pipe','-framerate','30','-vcodec','mjpeg','-i','pipe:0','-an','-c:v','libx264','-crf','15','-preset','veryfast','-pix_fmt','yuv420p','-movflags','+faststart',target],{stdio:['pipe','ignore','inherit']})
  const done=once(encoder,'close')
  for(let frame=0;frame<240;frame++){
   const material=frame<79?0:frame<139?1:frame<204?2:0
   const state=await page.evaluate(([f,m])=>{player.seek(f,m);return player.state},[frame,material])
   if(state.playing||state.material!==material||state.frame!==frame||errors.length)throw Error(JSON.stringify({state,errors}))
   const shot=await client.send('Page.captureScreenshot',{format:'jpeg',quality:96,optimizeForSpeed:true})
   if(!encoder.stdin.write(Buffer.from(shot.data,'base64')))await once(encoder.stdin,'drain')
   if(frame%20===0)console.log(frame,backend,(Date.now()-started)/1000)
  }
  encoder.stdin.end()
  if((await done)[0])throw Error('Encoder failed')
  encoder=null
  const meta=JSON.parse(execFileSync('ffprobe',['-v','error','-count_frames','-show_entries','stream=width,height,duration,avg_frame_rate,nb_read_frames,codec_name','-of','json',target])).streams[0]
  if(meta.nb_read_frames!=='240'||meta.avg_frame_rate!=='30/1'||+meta.duration!==8)throw Error('Frame contract failed')
  fs.writeFileSync(receipt,JSON.stringify({renderer:backend,meta,source:hash(source),geometry:hash(path.join(__dirname,'iris.js')),movie:hash(target),browser:b.version()},null,2))
 }finally { if(encoder)encoder.stdin.end();await b.close() }
}
main().catch(e=>{console.error(e);process.exit(1)})
