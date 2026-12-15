from pathlib import Path
from fractions import Fraction
import hashlib,sys,json,subprocess as sp
out=Path(__file__).resolve().parent/'out'
def hashfile(path):
    h=hashlib.sha256()
    with open(path,'rb') as f:
        for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
    return h.hexdigest()
def movie(path,w,h):
    meta=json.loads(sp.check_output(['ffprobe','-v','error','-show_streams','-show_format','-of','json',str(path)]))
    v,a=meta['streams']
    assert (v['codec_name'],v['width'],v['height'],v['pix_fmt'],v['nb_frames'])==('h264',w,h,'yuv420p','720')
    assert (a['codec_name'],a['channels'],a['sample_rate'])==('aac',2,'48000')
    assert all(abs(float(s['duration'])-24)<.001 for s in (v,a,meta['format']))
    assert Fraction(v['avg_frame_rate'])==30
    assert abs(float(a['start_time']))<.001 and abs(float(v['start_time']))<.001
    audio=sp.check_output(['ffmpeg','-v','error','-xerror','-i',str(path),'-map','0:a','-c','copy','-f','adts','-'])
    return dict(file=path.name,width=w,height=h,frames=720,fps=30,seconds=24,sha256=hashfile(path),
                audio_sha256=hashlib.sha256(audio).hexdigest(),channels=2,hz=48000,size=path.stat().st_size)
def inspect():
    info=[movie(out/'Unison.mp4',1920,1080),movie(out/'Unison-Phone.mp4',1080,1920)]
    assert info[0]['audio_sha256']==info[1]['audio_sha256']
    print(json.dumps(info,indent=2))
    (out/'masters.json').write_text(json.dumps(info,indent=2))
if __name__=='__main__':inspect()
