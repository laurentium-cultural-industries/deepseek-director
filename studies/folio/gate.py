"""FOLIO export contracts. Run from film or audio directory."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
def inspect(p):
    return json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams','-show_format','-of','json',p]))
def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()
part=sys.argv[1]
if part=='audio':
    p=Path('../outputs/score.wav')
    a=inspect(p)['streams'][0]
    assert a['channels']==2 and a['sample_rate']=='48000'
    assert a['duration_ts']==1152000 and a['codec_name'].startswith('pcm')
    subprocess.run(['ffmpeg','-nostdin','-xerror','-v','error','-i',p,'-f','null','-'],check=True)
    print('48kHz stereo',a['duration_ts'],'samples',sha(p))
elif part=='picture':
    p=Path('../outputs/picture.mp4')
    data=inspect(p)
    v=data['streams'][0]
    assert len(data['streams'])==1 and v['codec_name']=='h264'
    assert (v['width'],v['height'],v['pix_fmt'])==(1920,1080,'yuv420p')
    assert v['avg_frame_rate']=='30/1' and int(v['nb_frames'])==720 and abs(float(v['duration'])-24)<.001
    print('HD 30 fps 24 seconds',sha(p))
else:
    raise ValueError(part)
