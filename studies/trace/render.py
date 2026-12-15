"""Render the exact browser composition from Trace.html into a silent H.264 film."""
from hashlib import sha256
from pathlib import Path
from playwright.sync_api import sync_playwright
from time import monotonic
import argparse, json, os, shutil, subprocess

ROOT = Path(__file__).resolve().parent

def render(a):
    destination = a.output.resolve()
    if destination.suffix.lower() != '.mp4':
        raise ValueError("Use an MP4 output path")
    if destination.with_suffix('.proof.json').exists():
        raise FileExistsError(destination.with_suffix('.proof.json'))
    if destination.exists():
        raise FileExistsError(destination)
    h={}
    started=monotonic()
    with sync_playwright() as p:
        b=p.chromium.launch(executable_path=a.chrome,args=['--disable-gpu','--disable-dev-shm-usage'])
        page=b.new_page(viewport={'width':a.width,'height':a.height},device_scale_factor=1)
        page.goto((ROOT/'Trace.html').as_uri()+'?frame=0')
        page.wait_for_function('window.trace')
        session=page.context.new_cdp_session(page)
        import base64
        capture=lambda:base64.b64decode(session.send('Page.captureScreenshot',{'format':'png','optimizeForSpeed':True})['data'])
        encoder=subprocess.Popen(['ffmpeg','-hide_banner','-loglevel','error','-n','-f','image2pipe','-vcodec','png','-r','30','-i','-','-an','-c:v','libx264','-preset','veryfast','-crf','15','-pix_fmt','yuv420p','-movflags','+faststart',str(destination)],stdin=subprocess.PIPE)
        try:
            for frame in range(150):
                report=page.evaluate('(f)=>trace.seek(f)',frame)
                png=capture()
                if frame in range(89,97):
                    h[frame]=sha256(png).hexdigest()
                    if 90<=frame<=95:
                        assert report['hold'] and [report['x'],report['y']]==report['baseline']
                if frame%10==0:
                    print(frame,round(monotonic()-started,1),flush=True)
                encoder.stdin.write(png)
        finally:
            encoder.stdin.close()
            rc=encoder.wait()
            b.close()
    assert rc==0 and len(set(h[i] for i in range(90,96)))==1 and h[89]!=h[90]!=h[96],h
    probe=subprocess.check_output(['ffprobe','-v','error','-count_frames','-show_entries','stream=width,height,nb_read_frames,codec_name,avg_frame_rate,duration','-of','json',str(destination)])
    info=json.loads(probe)['streams'][0]
    assert info['nb_read_frames']=='150' and info['avg_frame_rate']=='30/1'
    result={'film':destination.name,'source_sha256':sha256((ROOT/'Trace.html').read_bytes()).hexdigest(),'film_sha256':sha256(destination.read_bytes()).hexdigest(),'png_sha256':h,'stream':info,'browser':b.version}
    destination.with_suffix('.proof.json').write_text(json.dumps(result,indent=2))
    print(json.dumps(result))

if __name__=='__main__':
    s=argparse.ArgumentParser()
    s.add_argument('output',type=Path)
    s.add_argument('--chrome',default=os.environ.get('CHROME') or shutil.which('chromium'))
    s.add_argument('--width',default=1280,type=int)
    s.add_argument('--height',default=720,type=int)
    render(s.parse_args())
